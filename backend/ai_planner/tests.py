from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch

from projects.models import Project
from workspaces.models import Workspace, WorkspaceMembership

from .schemas import validate_plan

User = get_user_model()


class AIPlanSchemaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="planner", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="Planning", slug="planning", created_by=self.user)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.user, role="owner")
        self.project = Project.objects.create(
            workspace=self.workspace, name="ERP", application_url="https://erp.example.com",
            created_by=self.user,
        )

    def test_valid_plan_and_sensitive_action_classification(self):
        result = validate_plan({
            "summary": "Create a purchase order and confirm it.",
            "questions": [],
            "steps": [
                {"id": "open-purchases", "action": "click",
                 "locator": {"strategy": "role", "value": "link", "name": "Purchases"}},
                {"id": "confirm-order", "action": "click",
                 "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"}},
            ],
        }, self.project)
        self.assertEqual(len(result["sensitive_steps"]), 1)
        self.assertEqual(result["sensitive_steps"][0]["step_id"], "confirm-order")

    def test_plan_cannot_navigate_to_unapproved_host(self):
        with self.assertRaises(Exception):
            validate_plan({
                "summary": "Visit an external host", "questions": [],
                "steps": [{"id": "external", "action": "navigate", "url": "https://evil.example"}],
            }, self.project)

    def test_plan_rejects_arbitrary_code_action(self):
        with self.assertRaises(Exception):
            validate_plan({
                "summary": "Run code", "questions": [],
                "steps": [{"id": "unsafe", "action": "run_javascript", "code": "alert(1)"}],
            }, self.project)

    @patch("ai_planner.views.generate_plan")
    def test_plan_endpoint_returns_trusted_policy_and_sensitive_gate(self, generate_plan):
        generate_plan.return_value = {
            "summary": "Create and confirm a purchase order",
            "questions": [],
            "steps": [
                {"id": "open-purchases", "action": "click",
                 "locator": {"strategy": "role", "value": "link", "name": "Purchases"}},
                {"id": "confirm-order", "action": "click",
                 "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"}},
            ],
        }
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {"instruction": "Open Purchases and confirm a purchase order", "mode": "task"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["approval_policy"], "trusted")
        self.assertFalse(response.data["eligible_for_trusted_execution"])
        self.assertFalse(response.data["execution_available"])
        self.assertEqual(response.data["sensitive_steps"][0]["step_id"], "confirm-order")

    def test_plan_endpoint_requires_workspace_access(self):
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {"instruction": "Open Purchases and create a new order", "mode": "task"},
            format="json",
        )
        # Provider configuration is checked only after project/workspace authorization.
        self.assertEqual(response.status_code, 503)
