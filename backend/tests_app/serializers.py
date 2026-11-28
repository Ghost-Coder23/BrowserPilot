from django.db import transaction
from rest_framework import serializers

from .models import TestCase, TestVersion
from .spec import validate_test_spec


class TestVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestVersion
        fields = ["id", "number", "title", "description", "spec", "published_at", "published_by"]
        read_only_fields = fields


class TestCaseSerializer(serializers.ModelSerializer):
    project = serializers.PrimaryKeyRelatedField(read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    current_version_number = serializers.IntegerField(source="current_version.number", read_only=True, allow_null=True)
    current_version_id = serializers.UUIDField(source="current_version.id", read_only=True, allow_null=True)
    versions = TestVersionSerializer(many=True, read_only=True)

    class Meta:
        model = TestCase
        fields = [
            "id", "project", "project_name", "title", "description", "status",
            "draft_spec", "current_version_number", "current_version_id", "versions", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "project", "status", "current_version_number", "current_version_id", "versions", "created_at", "updated_at"]

    def validate_title(self, title):
        project_id = self.instance.project_id if self.instance else self.context["view"].kwargs["project_id"]
        existing = TestCase.objects.filter(project_id=project_id, title=title)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A test with this title already exists in the project.")
        return title

    def validate_draft_spec(self, value):
        return validate_test_spec(value)

    @transaction.atomic
    def create(self, validated_data):
        return TestCase.objects.create(**validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if "draft_spec" in validated_data and validated_data["draft_spec"] != instance.draft_spec:
            instance.status = TestCase.Status.DRAFT
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        return instance
