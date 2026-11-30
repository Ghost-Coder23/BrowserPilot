import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("projects", "0001_initial"),
        ("workspaces", "0001_initial"),
        ("tests_app", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="TestSuite",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_test_suites", to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="test_suites", to="projects.project")),
                ("workspace", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="test_suites", to="workspaces.workspace")),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="TestSuiteItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("position", models.PositiveIntegerField()),
                ("suite", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="tests_app.testsuite")),
                ("test_version", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="suite_items", to="tests_app.testversion")),
            ],
            options={"ordering": ["position", "id"]},
        ),
        migrations.AddConstraint(
            model_name="testsuite",
            constraint=models.UniqueConstraint(fields=("project", "title"), name="unique_suite_title_per_project"),
        ),
        migrations.AddConstraint(
            model_name="testsuiteitem",
            constraint=models.UniqueConstraint(fields=("suite", "test_version"), name="unique_test_version_per_suite"),
        ),
        migrations.AddConstraint(
            model_name="testsuiteitem",
            constraint=models.UniqueConstraint(fields=("suite", "position"), name="unique_suite_item_position"),
        ),
    ]
