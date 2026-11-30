from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from projects.models import Project, AllowedDomain
from workspaces.models import Workspace, WorkspaceMembership
from tests_app.models import TestCase as BrowserTestCase, TestVersion
from .models import ExecutionRun
from executions.management.commands.run_browser_worker import Command as BrowserWorkerCommand

User = get_user_model()
SPEC = {"schema_version": 1, "steps": [{"id": "one", "action": "navigate", "url": "https://erp.example.com"}]}


class ExecutionApiTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="runner", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="Execution QA", slug="execution-qa", created_by=self.owner)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.owner, role="owner")
        self.project = Project.objects.create(
            workspace=self.workspace, name="ERP", application_url="https://erp.example.com", created_by=self.owner
        )
        AllowedDomain.objects.create(project=self.project, hostname="erp.example.com")
        self.test_case = BrowserTestCase.objects.create(
            workspace=self.workspace, project=self.project, title="Smoke test",
            created_by=self.owner, draft_spec=SPEC, status="published",
        )
        self.version = TestVersion.objects.create(
            test_case=self.test_case, number=1, title="Smoke test", description="",
            spec=SPEC, published_by=self.owner,
        )
        self.test_case.current_version = self.version
        self.test_case.save(update_fields=["current_version"])
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/runs/"

    def test_create_run_pins_published_version(self):
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 201)
        run = ExecutionRun.objects.get(pk=response.data["id"])
        self.assertEqual(run.test_version_id, self.version.id)
        self.assertEqual(run.status, ExecutionRun.Status.QUEUED)

    def test_run_requires_a_published_version(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_reusable_test_cannot_confirm_without_explicit_instruction(self):
        self.version.spec = {
            "schema_version": 1,
            "steps": [{
                "id": "confirm-order", "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"},
            }],
        }
        self.version.save(update_fields=["spec"])
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("explicitly request", response.data["detail"])

    def test_reusable_test_can_confirm_when_description_explicitly_requests_it(self):
        self.version.title = "Confirm purchase order"
        self.version.description = "Create and confirm a purchase order in staging."
        self.version.spec = {
            "schema_version": 1,
            "steps": [{
                "id": "confirm-order", "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"},
            }],
        }
        self.version.save(update_fields=["title", "description", "spec"])
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 201)

    def test_reusable_test_blocks_high_impact_actions(self):
        self.version.title = "Send purchase order"
        self.version.description = "Send purchase order to supplier."
        self.version.spec = {
            "schema_version": 1,
            "steps": [{
                "id": "send-order", "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Send"},
            }],
        }
        self.version.save(update_fields=["title", "description", "spec"])
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("workspace authorization", response.data["detail"])

    def test_paused_project_cannot_queue_execution(self):
        self.project.status = Project.Status.PAUSED
        self.project.save(update_fields=["status"])
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("active projects", response.data["detail"])

    def test_viewer_cannot_queue_execution(self):
        viewer = User.objects.create_user(username="readonly", password="Strong-test-pass-123")
        WorkspaceMembership.objects.create(workspace=self.workspace, user=viewer, role="viewer")
        self.client.force_authenticate(viewer)
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_run_cannot_use_version_from_another_project(self):
        other_project = Project.objects.create(
            workspace=self.workspace, name="Other", application_url="https://other.example.com", created_by=self.owner
        )
        response = self.client.post(self.url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(response.status_code, 201)
        wrong_url = f"/api/v1/workspaces/{self.workspace.id}/projects/{other_project.id}/runs/"
        wrong = self.client.post(wrong_url, {"test_version": str(self.version.id)}, format="json")
        self.assertEqual(wrong.status_code, 404)


class BrowserWorkerRecoveryTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="worker-recovery", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(
            name="Worker Recovery", slug="worker-recovery", created_by=self.owner
        )
        self.project = Project.objects.create(
            workspace=self.workspace,
            name="Recovery ERP",
            application_url="https://erp.example.com",
            created_by=self.owner,
        )
        self.test_case = BrowserTestCase.objects.create(
            workspace=self.workspace,
            project=self.project,
            title="Recovery smoke test",
            created_by=self.owner,
            draft_spec=SPEC,
            status="published",
        )
        self.version = TestVersion.objects.create(
            test_case=self.test_case,
            number=1,
            title="Recovery smoke test",
            description="",
            spec=SPEC,
            published_by=self.owner,
        )

    def test_worker_restart_fails_interrupted_runs_but_preserves_queued_runs(self):
        interrupted = ExecutionRun.objects.create(
            workspace=self.workspace,
            project=self.project,
            test_case=self.test_case,
            test_version=self.version,
            requested_by=self.owner,
            status=ExecutionRun.Status.RUNNING,
            started_at=timezone.now() - timedelta(minutes=10),
            heartbeat_at=timezone.now() - timedelta(minutes=10),
        )
        active = ExecutionRun.objects.create(
            workspace=self.workspace,
            project=self.project,
            test_case=self.test_case,
            test_version=self.version,
            requested_by=self.owner,
            status=ExecutionRun.Status.RUNNING,
            started_at=timezone.now(),
            heartbeat_at=timezone.now(),
        )
        queued = ExecutionRun.objects.create(
            workspace=self.workspace,
            project=self.project,
            test_case=self.test_case,
            test_version=self.version,
            requested_by=self.owner,
            status=ExecutionRun.Status.QUEUED,
        )

        recovered_count = BrowserWorkerCommand()._fail_interrupted_runs(stale_after=180)

        self.assertEqual(recovered_count, 1)
        interrupted.refresh_from_db()
        active.refresh_from_db()
        queued.refresh_from_db()
        self.assertEqual(interrupted.status, ExecutionRun.Status.FAILED)
        self.assertIsNotNone(interrupted.finished_at)
        self.assertIn("manually retrying", interrupted.error_message)
        self.assertEqual(active.status, ExecutionRun.Status.RUNNING)
        self.assertEqual(queued.status, ExecutionRun.Status.QUEUED)

    def test_claimed_run_starts_with_a_worker_heartbeat(self):
        queued = ExecutionRun.objects.create(
            workspace=self.workspace,
            project=self.project,
            test_case=self.test_case,
            test_version=self.version,
            requested_by=self.owner,
            status=ExecutionRun.Status.QUEUED,
        )

        claimed_id = BrowserWorkerCommand()._claim_next()

        self.assertEqual(claimed_id, queued.id)
        queued.refresh_from_db()
        self.assertEqual(queued.status, ExecutionRun.Status.RUNNING)
        self.assertIsNotNone(queued.started_at)
        self.assertIsNotNone(queued.heartbeat_at)
