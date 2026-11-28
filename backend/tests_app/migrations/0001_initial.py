import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("workspaces", "0001_initial"),
        ("projects", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="TestCase",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("published", "Published"), ("archived", "Archived")], default="draft", max_length=20)),
                ("draft_spec", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_test_cases", to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="test_cases", to="projects.project")),
                ("workspace", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="test_cases", to="workspaces.workspace")),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="TestVersion",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("number", models.PositiveIntegerField()),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("spec", models.JSONField()),
                ("published_at", models.DateTimeField(auto_now_add=True)),
                ("published_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="published_test_versions", to=settings.AUTH_USER_MODEL)),
                ("test_case", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="versions", to="browser_tests.testcase")),
            ],
            options={"ordering": ["-number"]},
        ),
        migrations.AddField(
            model_name="testcase",
            name="current_version",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="current_for", to="browser_tests.testversion"),
        ),
        migrations.AddConstraint(
            model_name="testcase",
            constraint=models.UniqueConstraint(fields=("project", "title"), name="unique_test_title_per_project"),
        ),
        migrations.AddConstraint(
            model_name="testversion",
            constraint=models.UniqueConstraint(fields=("test_case", "number"), name="unique_test_version_number"),
        ),
    ]
