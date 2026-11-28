import re
from urllib.parse import urlparse

from rest_framework import serializers

from tests_app.spec import validate_test_spec


MEDIUM_RISK = re.compile(r"\b(create|save|confirm|approve|validate|post|submit|finali[sz]e)\b", re.IGNORECASE)
HIGH_RISK = re.compile(r"\b(pay|payment|refund|delete|remove|cancel|send|email|transfer|withdraw)\b", re.IGNORECASE)


def classify_sensitive_steps(steps):
    sensitive = []
    for index, step in enumerate(steps):
        locator = step.get("locator") or {}
        # Only classify the intent of an activating control. Field labels and
        # user-entered values (for example, an Odoo "Email" login field) are not
        # business actions and must not trigger the high-impact policy.
        action = step.get("action")
        if action in {"click", "check", "uncheck", "press"} and locator.get("strategy") == "css":
            sensitive.append({
                "step_id": step["id"],
                "index": index,
                "action": action,
                "risk": "unknown",
                "trigger": None,
                "reason": "An opaque CSS selector does not reveal whether this control commits a business action.",
            })
            continue
        control_text = ""
        if action in {"click", "check", "uncheck", "press"}:
            control_text = " ".join(str(locator.get(key, "")) for key in ("name", "value"))
        searchable = " ".join((str(action or ""), control_text))
        high_match = HIGH_RISK.search(searchable)
        medium_match = MEDIUM_RISK.search(searchable)
        if high_match:
            risk = "high"
            trigger = high_match.group(1).lower()
        elif medium_match:
            risk = "medium"
            trigger = medium_match.group(1).lower()
        else:
            continue
        sensitive.append({
            "step_id": step["id"],
            "index": index,
            "action": step["action"],
            "risk": risk,
            "trigger": trigger,
            "reason": (
                "This action can move money, remove records, cancel work or contact external parties."
                if risk == "high" else
                "This action commits or submits a business record."
            ),
        })
    return sensitive


def trusted_execution_check(instruction, sensitive_steps, environment):
    """Conservative first-release trusted policy; no silent high-impact actions."""
    instruction = instruction or ""
    if environment == "production" and sensitive_steps:
        return False, "Sensitive actions are not allowed unattended in production."
    for item in sensitive_steps:
        if item["risk"] == "unknown":
            return False, "A click/submit action uses an opaque CSS selector. Use a semantic locator so BrowserPilot can assess its intent."
        if item["risk"] == "high":
            return False, "A high-impact action requires an explicit workspace authorization grant."
        if item["risk"] == "medium":
            trigger = item.get("trigger")
            terms = ("create", "save") if trigger in {"create", "save"} else ((trigger,) if trigger else ())
            requested = re.compile(r"\b(?:" + "|".join(re.escape(term) for term in terms) + r")\b", re.IGNORECASE) if terms else None
            if not requested or not requested.search(instruction):
                return False, "The instruction did not explicitly request this business-commit action."
    return True, ""


def validate_plan(plan, project):
    if not isinstance(plan, dict):
        raise serializers.ValidationError("The AI provider did not return a JSON object.")
    allowed = {"summary", "questions", "steps"}
    if set(plan) - allowed:
        raise serializers.ValidationError("The AI plan contains unsupported fields.")
    summary = plan.get("summary")
    questions = plan.get("questions", [])
    steps = plan.get("steps", [])
    if not isinstance(summary, str) or not summary.strip():
        raise serializers.ValidationError("The AI plan is missing a summary.")
    if not isinstance(questions, list) or not all(isinstance(item, str) for item in questions):
        raise serializers.ValidationError("AI questions must be an array of strings.")
    if not isinstance(steps, list):
        raise serializers.ValidationError("AI steps must be an array.")
    spec = validate_test_spec({"schema_version": 1, "steps": steps})

    allowed_hosts = {urlparse(project.application_url).hostname}
    allowed_hosts.update(project.allowed_domains.values_list("hostname", flat=True))
    for step in spec["steps"]:
        if step["action"] == "navigate":
            parsed = urlparse(step["url"])
            if parsed.scheme not in {"http", "https"} or parsed.hostname not in allowed_hosts:
                raise serializers.ValidationError(
                    "The AI plan attempted to navigate outside the project's approved domains."
                )
    return {
        "summary": summary.strip(),
        "questions": questions[:20],
        "spec": spec,
        "sensitive_steps": classify_sensitive_steps(spec["steps"]),
    }
