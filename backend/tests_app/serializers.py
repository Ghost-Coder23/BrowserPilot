from django.db import transaction
from rest_framework import serializers

from projects.models import Project
from .models import TestCase, TestVersion
from .spec import validate_test_spec


class TestVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestVersion
        fields = ["id", "number", "spec", "published_at", "published_by"]
        read_only_fields = fields


class TestCaseSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)
    current_version_number = serializers.IntegerField(source="current_version.number", read_only=True, allow_null=True)
    versions = TestVersionSerializer(many=True, read_only=True)

    class Meta:
        model = TestCase
        fields = [
            "id", "project", "project_name", "title", "description", "status",
            "draft_spec", "current_version_number", "versions", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "status", "current_version_number", "versions", "created_at", "updated_at"]

    def validate_project(self, project):
        workspace_id = self.context["view"].kwargs["workspace_id"]
        if project.workspace_id != workspace_id:
            raise serializers.ValidationError("The selected project does not belong to this workspace.")
        return project

    def validate_title(self, title):
        project = self.initial_data.get("project", getattr(self.instance, "project_id", None))
        existing = TestCase.objects.filter(project_id=project, title=title)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A test with this title already exists in the project.")
        return title

    def validate_draft_spec(self, value):
        return validate_test_spec(value)

    def validate(self, attrs):
        if self.instance and "project" in attrs and attrs["project"].id != self.instance.project_id:
            raise serializers.ValidationError({"project": "A test cannot be moved to another project."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        return TestCase.objects.create(**validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        return instance
