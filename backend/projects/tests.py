from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from workspaces.models import Workspace, WorkspaceMembership
from .models import Project, ProjectEnvironment

User = get_user_model()


class ProjectApiTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="Strong-test-pass-123")
        self.viewer = User.objects.create_user(username="viewer", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="QA Team", slug="qa-team", created_by=self.owner)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.owner, role="owner")
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.viewer, role="viewer")
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f"/api/v1/workspaces/{self.workspace.id}/projects/"

    def test_create_project_adds_application_host_to_allowlist(self):
        response = self.client.post(self.url, {
            "name": "Staging ERP", "application_url": "https://erp.example.com",
            "environment": "staging", "allowed_domains": ["assets.example.com"],
        }, format="json")
        self.assertEqual(response.status_code, 201)
        project = Project.objects.get(id=response.data["id"])
        self.assertSetEqual(set(project.allowed_domains.values_list("hostname", flat=True)), {"erp.example.com", "assets.example.com"})

    def test_rejects_localhost_target(self):
        response = self.client.post(self.url, {"name": "Local app", "application_url": "http://localhost:8000"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_viewer_cannot_create_project(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(self.url, {"name": "Nope", "application_url": "https://example.com"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_create_project_creates_default_environment(self):
        response = self.client.post(self.url, {
            "name": "QA Portal", "application_url": "https://qa.example.com",
            "environment": "staging",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        project = Project.objects.get(id=response.data["id"])
        environment = ProjectEnvironment.objects.get(project=project)
        self.assertTrue(environment.is_default)
        self.assertEqual(environment.base_url, project.application_url)

    def test_owner_can_archive_project(self):
        project = Project.objects.create(
            workspace=self.workspace, name="Archive me",
            application_url="https://archive.example.com", created_by=self.owner,
        )
        response = self.client.patch(
            f"{self.url}{project.id}/", {"status": "archived"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, "archived")

    def test_project_names_unique_per_workspace(self):
        Project.objects.create(workspace=self.workspace, name="Portal", application_url="https://portal.example.com", created_by=self.owner)
        response = self.client.post(self.url, {"name": "Portal", "application_url": "https://other.example.com"}, format="json")
        self.assertEqual(response.status_code, 400)
