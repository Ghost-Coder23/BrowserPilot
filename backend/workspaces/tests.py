from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Workspace, WorkspaceMembership

User = get_user_model()


class WorkspaceApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="Strong-test-pass-123")
        self.other = User.objects.create_user(username="outsider", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="Acme QA", slug="acme-qa", created_by=self.user)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.user, role="owner")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_workspace_list_is_membership_scoped(self):
        response = self.client.get("/api/v1/workspaces/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_workspace_creation_assigns_owner_membership(self):
        response = self.client.post("/api/v1/workspaces/", {"name": "New Team"}, format="json")
        self.assertEqual(response.status_code, 201)
        workspace = Workspace.objects.get(id=response.data["id"])
        self.assertTrue(workspace.memberships.filter(user=self.user, role="owner").exists())

    def test_non_member_cannot_read_workspace_projects(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(f"/api/v1/workspaces/{self.workspace.id}/projects/")
        self.assertEqual(response.status_code, 403)
