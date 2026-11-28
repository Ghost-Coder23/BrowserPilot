from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from projects.models import AllowedDomain, Project
from workspaces.models import Workspace, WorkspaceMembership
from tests_app.models import TestCase as BrowserTestCase
from tests_app.recording import build_recorded_spec

User = get_user_model()


class RecordingImportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="recorder", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="Recording QA", slug="recording-qa", created_by=self.user)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.user, role="owner")
        self.project = Project.objects.create(workspace=self.workspace, name="ERP", application_url="https://erp.example.com", created_by=self.user)
        AllowedDomain.objects.create(project=self.project, hostname="erp.example.com")
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/tests/recordings/import/"

    def test_import_creates_editable_draft(self):
        response = self.client.post(self.url, {"title": "Recorded login", "events": [
            {"action": "navigate", "url": "https://erp.example.com/login"},
            {"action": "fill", "locator": {"strategy": "label", "value": "Username"}, "value": "sensitive-entered-value"},
            {"action": "click", "locator": {"strategy": "role", "value": "button", "name": "Sign in"}},
        ]}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "draft")
        self.assertEqual(len(response.data["draft_spec"]["steps"]), 3)
        self.assertEqual(response.data["draft_spec"]["steps"][1]["value"], "{{REPLACE_ME}}")
        self.assertEqual(BrowserTestCase.objects.count(), 1)

    def test_import_rejects_external_navigation(self):
        with self.assertRaises(Exception):
            build_recorded_spec([{"action": "navigate", "url": "https://evil.example.net"}], {"erp.example.com"})

    def test_import_rejects_unsupported_action(self):
        with self.assertRaises(Exception):
            build_recorded_spec([{"action": "run_javascript"}], {"erp.example.com"})

    def test_viewer_cannot_import_recording(self):
        viewer = User.objects.create_user(username="recording-viewer", password="Strong-test-pass-123")
        WorkspaceMembership.objects.create(workspace=self.workspace, user=viewer, role="viewer")
        self.client.force_authenticate(viewer)
        response = self.client.post(self.url, {"events": []}, format="json")
        self.assertEqual(response.status_code, 403)
