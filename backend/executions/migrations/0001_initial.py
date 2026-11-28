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
        ("browser_tests", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="ExecutionRun",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("status", models.CharField(choices=[("queued", "Queued"), ("running", "Running"), ("passed", "Passed"), ("failed", "Failed"), ("cancelled", "Cancelled")], default="queued", max_length=20)),
                ("result", models.JSONField(blank=True, default=dict)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="execution_runs", to="projects.project")),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="requested_execution_runs", to=settings.AUTH_USER_MODEL)),
                ("test_case", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="execution_runs", to="browser_tests.testcase")),
                ("test_version", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="execution_runs", to="browser_tests.testversion")),
                ("workspace", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="execution_runs", to="workspaces.workspace")),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
