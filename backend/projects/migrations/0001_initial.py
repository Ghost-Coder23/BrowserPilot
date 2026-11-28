import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("workspaces", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=120)),
                ("description", models.TextField(blank=True)),
                ("application_url", models.URLField(max_length=2048)),
                ("environment", models.CharField(choices=[("development", "Development"), ("staging", "Staging"), ("production", "Production")], default="staging", max_length=20)),
                ("status", models.CharField(choices=[("active", "Active"), ("paused", "Paused"), ("archived", "Archived")], default="active", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_projects", to=settings.AUTH_USER_MODEL)),
                ("workspace", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="projects", to="workspaces.workspace")),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="AllowedDomain",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("hostname", models.CharField(max_length=253)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="allowed_domains", to="projects.project")),
            ],
            options={"ordering": ["hostname"]},
        ),
        migrations.CreateModel(
            name="ProjectEnvironment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=80)),
                ("base_url", models.URLField(max_length=2048)),
                ("is_default", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="environments", to="projects.project")),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.AddConstraint(
            model_name="project",
            constraint=models.UniqueConstraint(fields=("workspace", "name"), name="unique_project_name_per_workspace"),
        ),
        migrations.AddConstraint(
            model_name="alloweddomain",
            constraint=models.UniqueConstraint(fields=("project", "hostname"), name="unique_project_allowed_host"),
        ),
        migrations.AddConstraint(
            model_name="projectenvironment",
            constraint=models.UniqueConstraint(fields=("project", "name"), name="unique_environment_name_per_project"),
        ),
    ]
