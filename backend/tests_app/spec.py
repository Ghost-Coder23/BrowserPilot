from rest_framework import serializers

SPEC_VERSION = 1
ACTIONS = {
    "navigate", "click", "fill", "select", "check", "uncheck", "hover",
    "press", "scroll", "wait", "assert_visible", "assert_text",
    "assert_url", "assert_value", "screenshot",
}
LOCATOR_STRATEGIES = {"role", "label", "placeholder", "test_id", "css", "text"}


def validate_test_spec(value):
    if not isinstance(value, dict):
        raise serializers.ValidationError("The test spec must be a JSON object.")
    if value.get("schema_version") != SPEC_VERSION:
        raise serializers.ValidationError({"schema_version": f"Only schema version {SPEC_VERSION} is supported."})
    steps = value.get("steps")
    if not isinstance(steps, list):
        raise serializers.ValidationError({"steps": "Steps must be an array."})
    if len(steps) > 250:
        raise serializers.ValidationError({"steps": "A test cannot contain more than 250 steps."})

    for index, step in enumerate(steps):
        prefix = f"steps[{index}]"
        if not isinstance(step, dict):
            raise serializers.ValidationError({prefix: "Each step must be an object."})
        action = step.get("action")
        if action not in ACTIONS:
            raise serializers.ValidationError({prefix: f"Unsupported action. Allowed actions: {', '.join(sorted(ACTIONS))}."})
        if not isinstance(step.get("id"), str) or not step["id"].strip():
            raise serializers.ValidationError({prefix: "Each step requires a stable, non-empty id."})
        if "timeout_ms" in step and (not isinstance(step["timeout_ms"], int) or not 100 <= step["timeout_ms"] <= 120000):
            raise serializers.ValidationError({prefix: "timeout_ms must be between 100 and 120000."})
        if action == "navigate":
            if not isinstance(step.get("url"), str) or not step["url"].strip():
                raise serializers.ValidationError({prefix: "navigate requires a URL."})
        if action in {"click", "fill", "select", "check", "uncheck", "hover", "press",
                      "assert_visible", "assert_text", "assert_value"}:
            locator = step.get("locator")
            if not isinstance(locator, dict) or locator.get("strategy") not in LOCATOR_STRATEGIES:
                raise serializers.ValidationError({prefix: "This action requires a supported locator strategy."})
            if not isinstance(locator.get("value"), str) or not locator["value"].strip():
                raise serializers.ValidationError({prefix: "Locator value must be a non-empty string."})
            if locator["strategy"] == "role" and not isinstance(locator.get("name"), str):
                raise serializers.ValidationError({prefix: "Role locators require a name."})
        if action == "fill" and not isinstance(step.get("value"), str):
            raise serializers.ValidationError({prefix: "fill requires a string value."})
        if action == "select" and not isinstance(step.get("value"), str):
            raise serializers.ValidationError({prefix: "select requires a string value."})
        if action == "press" and not isinstance(step.get("key"), str):
            raise serializers.ValidationError({prefix: "press requires a key."})
        if action == "assert_text" and not isinstance(step.get("expected"), str):
            raise serializers.ValidationError({prefix: "assert_text requires expected text."})
        if action == "assert_url" and not isinstance(step.get("expected"), str):
            raise serializers.ValidationError({prefix: "assert_url requires an expected URL or pattern."})
        if action == "assert_value" and not isinstance(step.get("expected"), str):
            raise serializers.ValidationError({prefix: "assert_value requires an expected value."})
        if action == "wait" and not isinstance(step.get("condition"), str):
            raise serializers.ValidationError({prefix: "wait requires an explicit condition."})
    return value
