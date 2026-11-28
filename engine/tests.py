import unittest

from engine.security import TargetBlocked, validate_request_target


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


if __name__ == "__main__":
    unittest.main()
