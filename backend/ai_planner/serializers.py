from rest_framework import serializers


class PlanRequestSerializer(serializers.Serializer):
    instruction = serializers.CharField(min_length=8, max_length=6000)
    mode = serializers.ChoiceField(choices=("task", "test"), default="task")
    page_context = serializers.CharField(required=False, allow_blank=True, max_length=20000)
    environment_id = serializers.UUIDField(required=False)

    def validate_instruction(self, value):
        return value.strip()


class ExecuteTaskSerializer(serializers.Serializer):
    instruction = serializers.CharField(min_length=8, max_length=6000)
    summary = serializers.CharField(min_length=1, max_length=180)
    spec = serializers.JSONField()
    page_context = serializers.CharField(required=False, allow_blank=True, max_length=20000)
    environment_id = serializers.UUIDField(required=False)

    def validate_instruction(self, value):
        return value.strip()
