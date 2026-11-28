import uuid
from django.conf import settings
from django.db import models


class Project(models.Model):
    class Environment(models.TextChoices):
        DEVELOPMENT = "development", "Development"
        STAGING = "staging", "Staging"
        PRODUCTION = "production", "Production"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey("workspaces.Workspace", on_delete=models.CASCADE, related_name="projects")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    application_url = models.URLField(max_length=2048)
    environment = models.CharField(max_length=20, choices=Environment.choices, default=Environment.STAGING)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_projects")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["workspace", "name"], name="unique_project_name_per_workspace")
        ]

    def __str__(self):
        return self.name


class AllowedDomain(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="allowed_domains")
    hostname = models.CharField(max_length=253)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "hostname"], name="unique_project_allowed_host")]
        ordering = ["hostname"]

    def __str__(self):
        return self.hostname


class ProjectEnvironment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="environments")
    name = models.CharField(max_length=80)
    environment_type = models.CharField(max_length=20, choices=Project.Environment.choices, default=Project.Environment.STAGING)
    base_url = models.URLField(max_length=2048)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="unique_environment_name_per_project")
        ]
        ordering = ["name"]

    def __str__(self):
        return f"{self.project.name} / {self.name}"


class ProjectSecret(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    environment = models.ForeignKey(ProjectEnvironment, on_delete=models.CASCADE, related_name="secrets")
    name = models.CharField(max_length=64)
    encrypted_value = models.BinaryField()
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="updated_browserpilot_secrets")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["environment", "name"], name="unique_secret_name_per_environment")
        ]

    def __str__(self):
        return f"{self.environment} / {self.name}"
