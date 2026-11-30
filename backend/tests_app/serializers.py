from django.db import transaction
from rest_framework import serializers

from .models import TestCase, TestVersion, TestSuite, TestSuiteItem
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


class TestSuiteItemSerializer(serializers.ModelSerializer):
    test_version_id = serializers.UUIDField(source="test_version.id", read_only=True)
    test_title = serializers.CharField(source="test_version.title", read_only=True)
    test_case_id = serializers.UUIDField(source="test_version.test_case.id", read_only=True)
    version_number = serializers.IntegerField(source="test_version.number", read_only=True)

    class Meta:
        model = TestSuiteItem
        fields = ["id", "position", "test_version_id", "test_title", "test_case_id", "version_number"]


class TestSuiteSerializer(serializers.ModelSerializer):
    project = serializers.PrimaryKeyRelatedField(read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    items = TestSuiteItemSerializer(many=True, read_only=True)
    test_version_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, allow_empty=True
    )
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = TestSuite
        fields = [
            "id", "project", "project_name", "title", "description", "items",
            "test_version_ids", "created_by_username", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "project", "project_name", "items", "created_by_username", "created_at", "updated_at"]

    def validate_title(self, title):
        project_id = self.instance.project_id if self.instance else self.context["view"].kwargs["project_id"]
        existing = TestSuite.objects.filter(project_id=project_id, title=title)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A suite with this title already exists in the project.")
        return title

    def validate_test_version_ids(self, version_ids):
        if len(version_ids) != len(set(version_ids)):
            raise serializers.ValidationError("A test version can only appear once in a suite.")
        view = self.context["view"]
        project = view.get_project()
        versions = list(
            TestVersion.objects.filter(
                id__in=version_ids,
                test_case__workspace=project.workspace,
                test_case__project=project,
            ).exclude(test_case__status=TestCase.Status.ARCHIVED)
        )
        versions_by_id = {version.id: version for version in versions}
        missing = [str(version_id) for version_id in version_ids if version_id not in versions_by_id]
        if missing:
            raise serializers.ValidationError(
                "Every selected version must belong to this project and must not be archived."
            )

        # QuerySet iteration follows TestVersion.Meta.ordering (newest first),
        # which is not necessarily the order supplied by the suite editor.
        # Rebuild the list from the submitted IDs so create/update preserve the
        # user's explicit execution order.
        return [versions_by_id[version_id] for version_id in version_ids]

    @transaction.atomic
    def create(self, validated_data):
        versions = validated_data.pop("test_version_ids", [])
        suite = TestSuite.objects.create(**validated_data)
        self._replace_items(suite, versions)
        return suite

    @transaction.atomic
    def update(self, instance, validated_data):
        versions = validated_data.pop("test_version_ids", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if versions is not None:
            self._replace_items(instance, versions)
        return instance

    @staticmethod
    def _replace_items(suite, versions):
        suite.items.all().delete()
        TestSuiteItem.objects.bulk_create([
            TestSuiteItem(suite=suite, test_version=version, position=index)
            for index, version in enumerate(versions, start=1)
        ])
