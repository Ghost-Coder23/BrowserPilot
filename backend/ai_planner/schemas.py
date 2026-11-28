import re
from urllib.parse import urlparse

from rest_framework import serializers

from tests_app.spec import validate_test_spec


SENSITIVE_TERMS = re.compile(
    r"\\b(confirm|approve|validate|post|submit|pay|payment|delete|remove|cancel|send|purchase|place order|finali[sz]e)\\b",
    re.IGNORECASE,
)


def classify_sensitive_steps(steps):
    sensitive = []
    for index, step in enumerate(steps):
        searchable = " ".join(str(value) for value in step.values())
        if SENSITIVE_TERMS.search(searchable):
            sensitive.append({
                "step_id": step["id"],
                "index": index,
                "action": step["action"],
                "reason": "This step may commit a business change or trigger an external action.",
            })
    return sensitive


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
            if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
                raise serializers.ValidationError(
                    "The AI plan attempted to navigate outside the project's approved HTTPS domains."
                )
    return {
        "summary": summary.strip(),
        "questions": questions[:20],
        "spec": spec,
        "sensitive_steps": classify_sensitive_steps(spec["steps"]),
    }
