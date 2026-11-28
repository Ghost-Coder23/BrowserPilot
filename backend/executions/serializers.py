from rest_framework import serializers
from .models import ExecutionRun


class ExecutionRunSerializer(serializers.ModelSerializer):
    test_title = serializers.CharField(source="test_version.title", read_only=True)
    version_number = serializers.IntegerField(source="test_version.number", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    requested_by_username = serializers.CharField(source="requested_by.username", read_only=True)
    environment_name = serializers.CharField(source="environment.name", read_only=True, allow_null=True)
    environment_type = serializers.CharField(source="environment.environment_type", read_only=True, allow_null=True)

    class Meta:
        model = ExecutionRun
        fields = [
            "id", "project", "project_name", "test_case", "test_version",
            "test_title", "version_number", "requested_by_username", "environment_name", "environment_type", "status",
            "result", "error_message", "created_at", "started_at", "finished_at",
        ]
        read_only_fields = fields
