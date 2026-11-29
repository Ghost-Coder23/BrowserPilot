from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch

from executions.models import ExecutionRun
from projects.models import Project, ProjectEnvironment, ProjectSecret
from workspaces.models import Workspace, WorkspaceMembership

from .schemas import classify_sensitive_steps, trusted_execution_check, validate_plan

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
        self.environment = ProjectEnvironment.objects.create(project=self.project, name="Staging", base_url=self.project.application_url, is_default=True)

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

    def test_email_login_field_is_not_misclassified_as_an_email_action(self):
        steps = [
            {
                "id": "fill-email",
                "action": "fill",
                "locator": {"strategy": "label", "value": "Email"},
                "value": "{{secret:odoo_username}}",
            },
            {
                "id": "send-email",
                "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Email Supplier"},
            },
        ]
        sensitive = classify_sensitive_steps(steps)
        self.assertEqual([item["step_id"] for item in sensitive], ["send-email"])
        self.assertEqual(sensitive[0]["risk"], "high")

    def test_opaque_css_click_is_not_allowed_under_trusted_execution(self):
        sensitive = classify_sensitive_steps([{
            "id": "opaque-click",
            "action": "click",
            "locator": {"strategy": "css", "value": ".o_form_button_confirm"},
        }])
        self.assertEqual(sensitive[0]["risk"], "unknown")
        allowed, reason = trusted_execution_check("Click the button", sensitive, "staging")
        self.assertFalse(allowed)
        self.assertIn("semantic locator", reason)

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
    @patch("ai_planner.views.observe_page")
    def test_plan_endpoint_returns_trusted_policy_and_sensitive_gate(self, observe_page, generate_plan):
        observe_page.return_value = {"title": "Purchases", "url": "https://erp.example.com/web", "text": "Purchase Orders", "controls": [], "control_count": 0}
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
            {"instruction": "Open Purchases and confirm a purchase order", "mode": "task", "page_context": "Observed page controls: Purchases link, Confirm Order button"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["approval_policy"], "trusted")
        self.assertTrue(response.data["eligible_for_trusted_execution"])
        self.assertTrue(response.data["execution_available"])
        self.assertEqual(response.data["sensitive_steps"][0]["step_id"], "confirm-order")

    @patch("ai_planner.views.observe_page")
    def test_observe_endpoint_returns_sanitized_page_summary(self, observe_page):
        observe_page.return_value = {
            "title": "ERP Login", "url": "https://erp.example.com/login",
            "text": "Sign in", "controls": [{"role": "textbox", "name": "Username"}],
            "control_count": 1, "observation": "Read-only",
        }
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/observe/",
            {}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["observed"])
        self.assertEqual(response.data["page"]["title"], "ERP Login")

    @patch("ai_planner.views.generate_plan")
    @patch("ai_planner.views.observe_page")
    @patch("ai_planner.views.AIProjectMixin.environment_credentials")
    def test_authenticated_plan_context_contains_aliases_but_never_secret_values(self, environment_credentials, observe_page, generate_plan):
        ProjectSecret.objects.create(environment=self.environment, name="odoo_username", encrypted_value=b"ciphertext-user", updated_by=self.user)
        ProjectSecret.objects.create(environment=self.environment, name="odoo_password", encrypted_value=b"ciphertext-password", updated_by=self.user)
        environment_credentials.return_value = {
            "odoo_username": "qa-user@example.com",
            "odoo_password": "private-test-password",
        }
        observe_page.return_value = {
            "title": "Purchases",
            "url": self.project.application_url + "/web",
            "text": "Purchase Orders",
            "controls": [{"role": "link", "name": "Purchase Orders"}],
            "control_count": 1,
            "authentication_attempted": True,
            "login_page": {
                "title": "Login",
                "url": self.project.application_url + "/web/login",
                "text": "Log in",
                "controls": [{"role": "textbox", "name": "Email"}, {"role": "textbox", "name": "Password"}],
            },
            "credential_aliases_used": ["odoo_username", "odoo_password"],
        }
        generate_plan.return_value = {
            "summary": "Open Purchase Orders",
            "questions": [],
            "steps": [{
                "id": "open-po", "action": "click",
                "locator": {"strategy": "role", "value": "link", "name": "Purchase Orders"},
            }],
        }
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {"instruction": "Open Purchase Orders", "mode": "task", "environment_id": str(self.environment.id)},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        context = generate_plan.call_args.kwargs["page_context"]
        self.assertIn("odoo_username", context)
        self.assertIn("Login", context)
        self.assertIn("Purchase Orders", context)
        self.assertNotIn("qa-user@example.com", context)
        self.assertNotIn("private-test-password", context)

    @patch("ai_planner.views.generate_plan")
    @patch("ai_planner.views.observe_page")
    def test_selected_production_environment_blocks_unattended_confirmation(self, observe_page, generate_plan):
        production = ProjectEnvironment.objects.create(
            project=self.project,
            name="Live",
            environment_type=Project.Environment.PRODUCTION,
            base_url=self.project.application_url,
        )
        observe_page.return_value = {
            "title": "Purchase Orders", "url": self.project.application_url,
            "text": "Purchase Orders", "controls": [], "control_count": 0,
        }
        generate_plan.return_value = {
            "summary": "Confirm a purchase order", "questions": [],
            "steps": [{
                "id": "confirm-order", "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"},
            }],
        }
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {
                "instruction": "Confirm the purchase order",
                "mode": "task",
                "environment_id": str(production.id),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["eligible_for_trusted_execution"])
        self.assertIn("production", response.data["eligibility_reason"].lower())

    @patch("ai_planner.views.generate_plan")
    @patch("ai_planner.views.observe_page")
    def test_plan_automatically_observes_project_when_context_missing(self, observe_page, generate_plan):
        observe_page.return_value = {
            "title": "Purchases", "url": "https://erp.example.com/web",
            "text": "Purchase Orders", "controls": [{"role": "link", "name": "Purchase Orders"}],
            "control_count": 1,
        }
        generate_plan.return_value = {
            "summary": "Open Purchase Orders", "questions": [],
            "steps": [{"id": "open-po", "action": "click",
                       "locator": {"strategy": "role", "value": "link", "name": "Purchase Orders"}}],
        }
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {"instruction": "Open Purchase Orders", "mode": "task"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["page_observed"])
        self.assertIn("Purchase Orders", generate_plan.call_args.kwargs["page_context"])

    def test_trusted_policy_allows_explicit_confirm_in_staging(self):
        sensitive = [{"step_id": "confirm", "risk": "medium", "trigger": "confirm"}]
        allowed, reason = trusted_execution_check("Create and confirm the purchase order", sensitive, "staging")
        self.assertTrue(allowed)
        self.assertEqual(reason, "")

    def test_trusted_policy_requires_explicit_record_creation(self):
        sensitive = [{"step_id": "create-order", "risk": "medium", "trigger": "create"}]
        allowed, reason = trusted_execution_check("Create a new purchase order", sensitive, "staging")
        self.assertTrue(allowed)
        allowed, reason = trusted_execution_check("Open Purchases and inspect suppliers", sensitive, "staging")
        self.assertFalse(allowed)
        self.assertIn("explicitly request", reason)
        save_step = [{"step_id": "save-order", "risk": "medium", "trigger": "save"}]
        allowed, reason = trusted_execution_check("Create a new purchase order", save_step, "staging")
        self.assertTrue(allowed)

    def test_trusted_policy_blocks_unrequested_confirm(self):
        sensitive = [{"step_id": "confirm", "risk": "medium"}]
        allowed, reason = trusted_execution_check("Create a purchase order", sensitive, "staging")
        self.assertFalse(allowed)
        self.assertIn("explicitly request", reason)

    def test_trusted_policy_requires_the_same_sensitive_verb(self):
        sensitive = [{"step_id": "confirm", "risk": "medium", "trigger": "confirm"}]
        allowed, reason = trusted_execution_check("Submit the purchase order", sensitive, "staging")
        self.assertFalse(allowed)
        self.assertIn("explicitly request", reason)

    def test_trusted_policy_blocks_high_impact_actions(self):
        sensitive = [{"step_id": "delete", "risk": "high"}]
        allowed, reason = trusted_execution_check("Delete the old order", sensitive, "staging")
        self.assertFalse(allowed)
        self.assertIn("workspace authorization", reason)

    def test_trusted_policy_blocks_sensitive_production_actions(self):
        sensitive = [{"step_id": "confirm", "risk": "medium"}]
        allowed, reason = trusted_execution_check("Confirm the purchase order", sensitive, "production")
        self.assertFalse(allowed)
        self.assertIn("production", reason)

    def test_ai_execute_endpoint_queues_one_time_task(self):
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/execute/",
            {
                "instruction": "Open Purchases and click the Create button",
                "summary": "Open Purchases and start a new order",
                "spec": {
                    "schema_version": 1,
                    "steps": [{
                        "id": "open-purchases", "action": "click",
                        "locator": {"strategy": "role", "value": "link", "name": "Purchases"},
                    }],
                },
            },
            format="json",
        )
        self.assertEqual(response.status_code, 202)
        self.assertTrue(response.data["queued"])
        run = ExecutionRun.objects.get(pk=response.data["run"]["id"])
        self.assertEqual(run.status, ExecutionRun.Status.QUEUED)
        self.assertIn("AI task", run.test_case.title)
        self.assertEqual(run.test_version.spec["steps"][0]["id"], "open-purchases")

    def test_ai_execute_accepts_saved_secret_alias_and_scopes_run_to_environment(self):
        import os
        from unittest.mock import patch
        from projects.vault import encrypt_secret

        with patch.dict(os.environ, {"BROWSERPILOT_VAULT_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="}):
            ProjectSecret.objects.create(
                environment=self.environment,
                name="odoo_password",
                encrypted_value=encrypt_secret("test-only-password"),
                updated_by=self.user,
            )
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/execute/",
            {
                "instruction": "Sign in using the saved odoo password",
                "summary": "Sign in to ERP",
                "environment_id": str(self.environment.id),
                "spec": {
                    "schema_version": 1,
                    "steps": [{
                        "id": "fill-password", "action": "fill",
                        "locator": {"strategy": "label", "value": "Password"},
                        "value": "{{secret:odoo_password}}",
                    }],
                },
            },
            format="json",
        )
        self.assertEqual(response.status_code, 202)
        run = ExecutionRun.objects.get(pk=response.data["run"]["id"])
        self.assertEqual(run.environment, self.environment)
        self.assertEqual(run.test_version.spec["steps"][0]["value"], "{{secret:odoo_password}}")
        self.assertNotIn("test-only-password", str(run.test_version.spec))

    def test_ai_execute_rejects_missing_secret_alias(self):
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/execute/",
            {
                "instruction": "Sign in using the saved password",
                "summary": "Sign in to ERP",
                "environment_id": str(self.environment.id),
                "spec": {
                    "schema_version": 1,
                    "steps": [{
                        "id": "fill-password", "action": "fill",
                        "locator": {"strategy": "label", "value": "Password"},
                        "value": "{{secret:missing_password}}",
                    }],
                },
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ExecutionRun.objects.count(), 0)

    def test_ai_execute_endpoint_blocks_unrequested_confirmation(self):
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/execute/",
            {
                "instruction": "Create a purchase order",
                "summary": "Create a purchase order",
                "spec": {
                    "schema_version": 1,
                    "steps": [{
                        "id": "confirm-order", "action": "click",
                        "locator": {"strategy": "role", "value": "button", "name": "Confirm Order"},
                    }],
                },
            },
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertFalse(response.data["queued"])
        self.assertEqual(ExecutionRun.objects.count(), 0)

    @patch("ai_planner.views.observe_page")
    def test_plan_endpoint_requires_workspace_access(self, observe_page):
        observe_page.return_value = {"title": "Purchases", "url": "https://erp.example.com/web", "text": "Purchase Orders", "controls": [], "control_count": 0}
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}/ai/plan/",
            {"instruction": "Open Purchases and create a new order", "mode": "task", "page_context": "Fixture controls: Purchases"},
            format="json",
        )
        # Provider configuration is checked only after project/workspace authorization.
        self.assertEqual(response.status_code, 503)
