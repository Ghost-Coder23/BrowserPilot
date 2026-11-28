from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from projects.models import Project
from workspaces.models import Workspace, WorkspaceMembership
from .models import TestCase as BrowserTestCase, TestVersion

User = get_user_model()
VALID_SPEC = {
    "schema_version": 1,
    "steps": [
        {"id": "step-1", "action": "navigate", "url": "https://erp.example.com"},
        {"id": "step-2", "action": "click", "locator": {"strategy": "role", "value": "button", "name": "Sign in"}},
    ],
}


class TestAuthoringApiTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="author", password="Strong-test-pass-123")
        self.other = User.objects.create_user(username="outsider", password="Strong-test-pass-123")
        self.business_user = User.objects.create_user(username="business", password="Strong-test-pass-123")
        self.viewer = User.objects.create_user(username="viewer", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="QA", slug="qa", created_by=self.owner)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.owner, role="owner")
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.business_user, role="business")
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.viewer, role="viewer")
        self.project = Project.objects.create(
            workspace=self.workspace, name="ERP", application_url="https://erp.example.com", created_by=self.owner
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/tests/"

    def test_create_and_publish_immutable_version(self):
        response = self.client.post(self.url, {
            "title": "Login workflow", "description": "Verify login", "draft_spec": VALID_SPEC,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        test_id = response.data["id"]
        published = self.client.post(f"{self.url}{test_id}/publish/")
        self.assertEqual(published.status_code, 201)
        self.assertEqual(published.data["number"], 1)
        self.assertEqual(TestVersion.objects.get(test_case_id=test_id).spec, VALID_SPEC)
        self.assertEqual(TestVersion.objects.get(test_case_id=test_id).title, "Login workflow")

        changed = {**VALID_SPEC, "steps": [VALID_SPEC["steps"][0]]}
        updated = self.client.patch(f"{self.url}{test_id}/", {
            "title": "Updated login workflow", "draft_spec": changed,
        }, format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(TestVersion.objects.get(test_case_id=test_id, number=1).spec, VALID_SPEC)
        self.assertEqual(TestVersion.objects.get(test_case_id=test_id, number=1).title, "Login workflow")
        self.assertEqual(updated.data["status"], "draft")
        blocked_delete = self.client.delete(f"{self.url}{test_id}/")
        self.assertEqual(blocked_delete.status_code, 400)

        republished = self.client.post(f"{self.url}{test_id}/publish/")
        self.assertEqual(republished.status_code, 201)
        self.assertEqual(republished.data["number"], 2)
        self.assertEqual(republished.data["title"], "Updated login workflow")
        archived = self.client.post(f"{self.url}{test_id}/archive/")
        self.assertEqual(archived.status_code, 200)
        self.assertEqual(archived.data["status"], "archived")
        blocked_edit = self.client.patch(f"{self.url}{test_id}/", {"title": "Cannot edit"}, format="json")
        self.assertEqual(blocked_edit.status_code, 400)

    def test_rejects_unsupported_action(self):
        bad = {"schema_version": 1, "steps": [{"id": "bad", "action": "run_javascript"}]}
        response = self.client.post(self.url, {"title": "Unsafe", "draft_spec": bad}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rejects_project_from_another_workspace(self):
        other_workspace = Workspace.objects.create(name="Other", slug="other", created_by=self.owner)
        other_project = Project.objects.create(
            workspace=other_workspace, name="Other project",
            application_url="https://other.example.com", created_by=self.owner
        )
        other_project_url = f"/api/v1/workspaces/{self.workspace.id}/projects/{other_project.id}/tests/"
        response = self.client.post(other_project_url, {
            "title": "Cross tenant", "draft_spec": VALID_SPEC,
        }, format="json")
        self.assertEqual(response.status_code, 404)

    def test_non_member_cannot_list_tests(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_business_member_can_create_uat_test(self):
        self.client.force_authenticate(self.business_user)
        response = self.client.post(self.url, {
            "title": "Business UAT login", "draft_spec": VALID_SPEC,
        }, format="json")
        self.assertEqual(response.status_code, 201)

    def test_viewer_cannot_create_test(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(self.url, {
            "title": "Read only", "draft_spec": VALID_SPEC,
        }, format="json")
        self.assertEqual(response.status_code, 403)
