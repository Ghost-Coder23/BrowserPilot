from urllib.parse import urlsplit

from rest_framework import serializers

from .models import AllowedDomain, Project, ProjectEnvironment
from .validators import validate_allowed_hostname, validate_target_url


class ProjectEnvironmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectEnvironment
        fields = ["id", "name", "environment_type", "base_url", "is_default", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_base_url(self, value):
        validate_target_url(value)
        return value


class ProjectSerializer(serializers.ModelSerializer):
    allowed_domains = serializers.ListField(
        child=serializers.CharField(max_length=253), write_only=True, required=False
    )
    allowed_hosts = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "name", "description", "application_url", "environment", "status",
            "allowed_domains", "allowed_hosts", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_allowed_hosts(self, obj):
        return list(obj.allowed_domains.values_list("hostname", flat=True))

    def validate_name(self, value):
        workspace_id = self.context["view"].kwargs["workspace_id"]
        existing = Project.objects.filter(workspace_id=workspace_id, name=value)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A project with this name already exists in this workspace.")
        return value

    def validate_application_url(self, value):
        validate_target_url(value)
        return value

    def validate_allowed_domains(self, values):
        normalized = [validate_allowed_hostname(value) for value in values]
        if len(normalized) != len(set(normalized)):
            raise serializers.ValidationError("Allowed domains must be unique.")
        return normalized

    def validate(self, attrs):
        url = attrs.get("application_url", getattr(self.instance, "application_url", ""))
        if url:
            app_host = (urlsplit(url).hostname or "").lower().rstrip(".")
            if "allowed_domains" in attrs:
                hosts = attrs["allowed_domains"]
            elif self.instance:
                hosts = list(self.instance.allowed_domains.values_list("hostname", flat=True))
            else:
                hosts = []
            # The primary application host is always included, even when the caller omits the list.
            attrs["allowed_domains"] = list(dict.fromkeys([app_host, *hosts]))
        return attrs

    def create(self, validated_data):
        domains = validated_data.pop("allowed_domains", [])
        project = Project.objects.create(**validated_data)
        AllowedDomain.objects.bulk_create([
            AllowedDomain(project=project, hostname=host) for host in domains
        ])
        ProjectEnvironment.objects.create(
            project=project,
            name=project.get_environment_display(),
            base_url=project.application_url,
            environment_type=project.environment,
            is_default=True,
        )
        return project

    def update(self, instance, validated_data):
        domains = validated_data.pop("allowed_domains", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if "environment" in validated_data:
            instance.environments.filter(is_default=True).update(environment_type=instance.environment)
        if domains is not None:
            normalized = list(dict.fromkeys(domains))
            instance.allowed_domains.exclude(hostname__in=normalized).delete()
            existing = set(instance.allowed_domains.values_list("hostname", flat=True))
            AllowedDomain.objects.bulk_create([
                AllowedDomain(project=instance, hostname=item)
                for item in normalized if item not in existing
            ])
        return instance
