import uuid
from django.conf import settings
from django.db import models


class ExecutionRun(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey("workspaces.Workspace", on_delete=models.CASCADE, related_name="execution_runs")
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="execution_runs")
    test_case = models.ForeignKey("tests_app.TestCase", on_delete=models.PROTECT, related_name="execution_runs")
    test_version = models.ForeignKey("tests_app.TestVersion", on_delete=models.PROTECT, related_name="execution_runs")
    environment = models.ForeignKey("projects.ProjectEnvironment", on_delete=models.PROTECT, null=True, blank=True, related_name="execution_runs")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requested_execution_runs")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    heartbeat_at = models.DateTimeField(null=True, blank=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.test_case.title} · {self.status}"
