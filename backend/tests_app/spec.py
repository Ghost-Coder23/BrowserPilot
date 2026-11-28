from rest_framework import serializers

SPEC_VERSION = 1
ACTIONS = {
    "navigate", "click", "fill", "select", "check", "uncheck", "hover",
    "press", "scroll", "wait", "assert_visible", "assert_text",
    "assert_url", "assert_value", "screenshot",
}
LOCATOR_STRATEGIES = {"role", "label", "placeholder", "test_id", "css", "text"}
STEP_KEYS = {
    "navigate": {"id", "action", "url", "wait_until", "timeout_ms"},
    "click": {"id", "action", "locator", "button", "click_count", "timeout_ms"},
    "fill": {"id", "action", "locator", "value", "timeout_ms"},
    "select": {"id", "action", "locator", "value", "timeout_ms"},
    "check": {"id", "action", "locator", "timeout_ms"},
    "uncheck": {"id", "action", "locator", "timeout_ms"},
    "hover": {"id", "action", "locator", "timeout_ms"},
    "press": {"id", "action", "locator", "key", "timeout_ms"},
    "scroll": {"id", "action", "direction", "amount", "x", "y", "timeout_ms"},
    "wait": {"id", "action", "condition", "locator", "expected", "state", "timeout_ms"},
    "assert_visible": {"id", "action", "locator", "timeout_ms"},
    "assert_text": {"id", "action", "locator", "expected", "exact", "timeout_ms"},
    "assert_url": {"id", "action", "expected", "timeout_ms"},
    "assert_value": {"id", "action", "locator", "expected", "timeout_ms"},
    "screenshot": {"id", "action", "name"},
}


def _validate_locator(locator, prefix):
    if not isinstance(locator, dict):
        raise serializers.ValidationError({prefix: "This action requires a locator object."})
    if set(locator) - {"strategy", "value", "name"}:
        raise serializers.ValidationError({prefix: "Locator contains unsupported fields."})
    if locator.get("strategy") not in LOCATOR_STRATEGIES:
        raise serializers.ValidationError({prefix: "Unsupported locator strategy."})
    if not isinstance(locator.get("value"), str) or not locator["value"].strip():
        raise serializers.ValidationError({prefix: "Locator value must be a non-empty string."})
    if locator["strategy"] == "role" and (not isinstance(locator.get("name"), str) or not locator["name"].strip()):
        raise serializers.ValidationError({prefix: "Role locators require an accessible name."})


def validate_test_spec(value):
    if not isinstance(value, dict):
        raise serializers.ValidationError("The test spec must be a JSON object.")
    if set(value) - {"schema_version", "steps"}:
        raise serializers.ValidationError("The test spec contains unsupported top-level fields.")
    if value.get("schema_version") != SPEC_VERSION:
        raise serializers.ValidationError({"schema_version": f"Only schema version {SPEC_VERSION} is supported."})
    steps = value.get("steps")
    if not isinstance(steps, list):
        raise serializers.ValidationError({"steps": "Steps must be an array."})
    if len(steps) > 250:
        raise serializers.ValidationError({"steps": "A test cannot contain more than 250 steps."})

    seen_ids = set()
    for index, step in enumerate(steps):
        prefix = f"steps[{index}]"
        if not isinstance(step, dict):
            raise serializers.ValidationError({prefix: "Each step must be an object."})
        action = step.get("action")
        if action not in ACTIONS:
            raise serializers.ValidationError({prefix: f"Unsupported action. Allowed actions: {', '.join(sorted(ACTIONS))}."})
        if set(step) - STEP_KEYS[action]:
            raise serializers.ValidationError({prefix: "Step contains unsupported fields."})
        step_id = step.get("id")
        if not isinstance(step_id, str) or not step_id.strip() or step_id in seen_ids:
            raise serializers.ValidationError({prefix: "Each step requires a unique, non-empty id."})
        seen_ids.add(step_id)
        if "timeout_ms" in step and (not isinstance(step["timeout_ms"], int) or isinstance(step["timeout_ms"], bool) or not 100 <= step["timeout_ms"] <= 120000):
            raise serializers.ValidationError({prefix: "timeout_ms must be between 100 and 120000."})
        if action == "navigate":
            if not isinstance(step.get("url"), str) or not step["url"].strip():
                raise serializers.ValidationError({prefix: "navigate requires a URL."})
            if step.get("wait_until", "domcontentloaded") not in {"load", "domcontentloaded", "networkidle", "commit"}:
                raise serializers.ValidationError({prefix: "Unsupported navigation wait condition."})
        if action in {"click", "fill", "select", "check", "uncheck", "hover", "press",
                      "assert_visible", "assert_text", "assert_value"}:
            _validate_locator(step.get("locator"), prefix)
        if action == "fill" and not isinstance(step.get("value"), str):
            raise serializers.ValidationError({prefix: "fill requires a string value."})
        if action == "select" and not isinstance(step.get("value"), str):
            raise serializers.ValidationError({prefix: "select requires a string value."})
        if action == "press" and (not isinstance(step.get("key"), str) or not step["key"].strip()):
            raise serializers.ValidationError({prefix: "press requires a key."})
        if action == "click" and step.get("button", "left") not in {"left", "right", "middle"}:
            raise serializers.ValidationError({prefix: "Unsupported mouse button."})
        if action == "click" and ("click_count" in step) and (not isinstance(step["click_count"], int) or not 1 <= step["click_count"] <= 3):
            raise serializers.ValidationError({prefix: "click_count must be between 1 and 3."})
        if action == "scroll":
            if step.get("direction", "down") not in {"up", "down", "left", "right"}:
                raise serializers.ValidationError({prefix: "scroll direction must be up, down, left or right."})
            if "amount" in step and (not isinstance(step["amount"], int) or isinstance(step["amount"], bool) or not 1 <= step["amount"] <= 5000):
                raise serializers.ValidationError({prefix: "scroll amount must be between 1 and 5000."})
        if action == "wait":
            if step.get("condition") not in {"visible", "hidden", "url", "load_state", "timeout"}:
                raise serializers.ValidationError({prefix: "Unsupported wait condition."})
            if step["condition"] in {"visible", "hidden"}:
                _validate_locator(step.get("locator"), prefix)
            if step["condition"] == "url" and not isinstance(step.get("expected"), str):
                raise serializers.ValidationError({prefix: "URL waits require expected text."})
            if step["condition"] == "load_state" and step.get("state", "load") not in {"load", "domcontentloaded", "networkidle"}:
                raise serializers.ValidationError({prefix: "Unsupported load state."})
        if action in {"assert_text", "assert_url", "assert_value"} and not isinstance(step.get("expected"), str):
            raise serializers.ValidationError({prefix: f"{action} requires expected text."})
        if action == "assert_text" and "exact" in step and not isinstance(step["exact"], bool):
            raise serializers.ValidationError({prefix: "exact must be a boolean."})
    return value
