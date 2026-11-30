import unittest

from engine.security import TargetBlocked, validate_request_target
from engine.executor import _redact_text, _safe_url


class TargetSecurityTests(unittest.TestCase):
    def test_rejects_host_not_in_project_allowlist(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("https://outside.example.com", {"erp.example.com"})

    def test_rejects_loopback_even_if_allowlisted(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("http://127.0.0.1:8000", {"127.0.0.1"})

    def test_rejects_localhost_even_if_allowlisted(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("http://localhost:8000", {"localhost"})

    def test_rejects_non_http_schemes(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("file:///etc/passwd", {"erp.example.com"})


class EvidencePrivacyTests(unittest.TestCase):
    def test_known_credentials_are_redacted_from_error_text(self):
        message = "Expected value private-password but got private-password"
        self.assertEqual(
            _redact_text(message, {"password": "private-password"}),
            "Expected value [REDACTED] but got [REDACTED]",
        )

    def test_evidence_url_drops_query_and_fragment(self):
        self.assertEqual(
            _safe_url("https://user:private@erp.example.com/web?access_token=private#record"),
            "https://erp.example.com/web",
        )


if __name__ == "__main__":
    unittest.main()
