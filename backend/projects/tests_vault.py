import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient

from projects.models import Project, ProjectEnvironment, ProjectSecret
from projects.vault import decrypt_secret, encrypt_secret, get_fernet
from workspaces.models import Workspace, WorkspaceMembership


User = get_user_model()


class CredentialVaultTests(TestCase):
    def setUp(self):
        self.key = "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
        self.key_patch = patch.dict(os.environ, {"BROWSERPILOT_VAULT_KEY": self.key})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        self.user = User.objects.create_user(username="vault-admin", password="Strong-test-pass-123")
        self.workspace = Workspace.objects.create(name="Vault", slug="vault", created_by=self.user)
        WorkspaceMembership.objects.create(workspace=self.workspace, user=self.user, role="owner")
        self.project = Project.objects.create(
            workspace=self.workspace, name="ERP", application_url="https://erp.example.com",
            created_by=self.user,
        )
        self.environment = ProjectEnvironment.objects.create(project=self.project, name="Staging", base_url=self.project.application_url, is_default=True)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = (
            f"/api/v1/workspaces/{self.workspace.id}/projects/{self.project.id}"
            f"/environments/{self.environment.id}/secrets/"
        )

    def test_vault_requires_a_configured_encryption_key(self):
        with patch.dict(os.environ, {"BROWSERPILOT_VAULT_KEY": ""}):
            with self.assertRaises(ImproperlyConfigured):
                get_fernet()

    def test_encryption_round_trip(self):
        ciphertext = encrypt_secret("not-a-real-password")
        self.assertNotIn(b"not-a-real-password", ciphertext)
        self.assertEqual(decrypt_secret(ciphertext), "not-a-real-password")

    def test_secret_create_never_returns_plaintext_and_list_only_metadata(self):
        response = self.client.post(self.url, {"name": "odoo_password", "value": "not-a-real-password"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("value", response.data)
        self.assertNotIn("not-a-real-password", str(response.data))
        stored = ProjectSecret.objects.get(environment=self.environment, name="odoo_password")
        self.assertNotIn(b"not-a-real-password", bytes(stored.encrypted_value))
        listing = self.client.get(self.url)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data[0]["name"], "odoo_password")
        self.assertNotIn("encrypted_value", listing.data[0])

    def test_secret_names_are_strictly_validated(self):
        response = self.client.post(self.url, {"name": "Odoo Password", "value": "secret"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_credentials_are_environment_scoped(self):
        other = ProjectEnvironment.objects.create(project=self.project, name="Production", base_url="https://erp.example.com")
        self.client.post(self.url, {"name": "password", "value": "staging-value"}, format="json")
        other_url = self.url.replace(str(self.environment.id), str(other.id))
        self.assertEqual(self.client.get(other_url).data, [])

    def test_secret_delete_is_environment_scoped(self):
        response = self.client.post(self.url, {"name": "password", "value": "secret"}, format="json")
        secret_id = response.data["id"]
        delete_url = self.url.rstrip("/") + "/" + secret_id + "/"
        self.assertEqual(self.client.delete(delete_url).status_code, 204)
        self.assertFalse(ProjectSecret.objects.filter(pk=secret_id).exists())

    def test_encrypted_secret_is_not_readable_to_another_workspace(self):
        other = User.objects.create_user(username="other", password="Strong-test-pass-123")
        other_workspace = Workspace.objects.create(name="Other", slug="other", created_by=other)
        WorkspaceMembership.objects.create(workspace=other_workspace, user=other, role="owner")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
