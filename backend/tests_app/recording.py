from urllib.parse import urlsplit
from rest_framework import serializers
from projects.validators import validate_target_url
from .spec import validate_test_spec


def build_recorded_spec(events, allowed_hosts):
    if not isinstance(events, list):
        raise serializers.ValidationError({"events": "Recorded events must be an array."})
    if len(events) > 250:
        raise serializers.ValidationError({"events": "A recording can contain at most 250 actions."})
    steps = []
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict):
            raise serializers.ValidationError({"events": f"Event {index} must be an object."})
        action = event.get("action")
        if action == "navigate":
            url = event.get("url")
            validate_target_url(url)
            hostname = (urlsplit(url).hostname or "").lower().rstrip(".")
            if hostname not in allowed_hosts:
                raise serializers.ValidationError({"events": f"Event {index} navigates to a hostname outside this project's allowlist."})
            step = {"id": f"recorded-{index:03d}", "action": "navigate", "url": url}
        elif action in {"click", "fill", "select", "check", "uncheck", "hover", "press", "scroll"}:
            step = {"id": f"recorded-{index:03d}", "action": action}
            if action == "scroll":
                step.update({"direction": event.get("direction", "down"), "amount": event.get("amount", 600), "x": event.get("x", 0), "y": event.get("y", 0)})
            else:
                locator = event.get("locator")
                if not isinstance(locator, dict):
                    raise serializers.ValidationError({"events": f"Event {index} is missing a locator."})
                step["locator"] = locator
                if action in {"fill", "select"}:
                    candidate = event.get("value")
                    step["value"] = candidate if candidate in {"{{REPLACE_ME}}", "{{REDACTED}}"} else "{{REPLACE_ME}}"
                if action == "press":
                    step["key"] = event.get("key", "Enter")
        else:
            raise serializers.ValidationError({"events": f"Event {index} has an unsupported action."})
        steps.append(step)
    return validate_test_spec({"schema_version": 1, "steps": steps})
