import socket
import unittest
from unittest.mock import patch

from engine.security import TargetBlocked, validate_request_target


class BrowserTargetValidationTests(unittest.TestCase):
    def test_allows_approved_public_host_with_public_dns(self):
        records = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
        ]
        with patch("engine.security.socket.getaddrinfo", return_value=records):
            self.assertTrue(
                validate_request_target(
                    "https://erp.example.com/login",
                    {"erp.example.com"},
                )
            )

    def test_normalises_case_and_trailing_dot(self):
        records = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
        ]
        with patch("engine.security.socket.getaddrinfo", return_value=records):
            self.assertTrue(
                validate_request_target(
                    "https://ERP.EXAMPLE.COM./",
                    {"erp.example.com"},
                )
            )

    def test_rejects_host_not_in_allowlist(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("https://attacker.example/", {"erp.example.com"})

    def test_rejects_private_ipv4_literal(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("http://127.0.0.1/admin", {"127.0.0.1"})

    def test_rejects_private_ipv6_literal(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("http://[::1]/admin", {"::1"})

    def test_rejects_public_hostname_with_any_private_dns_answer(self):
        records = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.12", 443)),
        ]
        with patch("engine.security.socket.getaddrinfo", return_value=records):
            with self.assertRaises(TargetBlocked):
                validate_request_target("https://erp.example.com/", {"erp.example.com"})

    def test_rejects_localhost_names_even_when_allowlisted(self):
        for hostname in ("localhost", "admin.localhost", "printer.local"):
            with self.subTest(hostname=hostname):
                with self.assertRaises(TargetBlocked):
                    validate_request_target(f"http://{hostname}/", {hostname})

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("https://user:password@erp.example.com/", {"erp.example.com"})

    def test_rejects_non_http_schemes(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("file:///etc/passwd", {"erp.example.com"})

    def test_rejects_invalid_port(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("https://erp.example.com:99999/", {"erp.example.com"})

    def test_rejects_control_characters(self):
        with self.assertRaises(TargetBlocked):
            validate_request_target("https://erp.example.com/\nadmin", {"erp.example.com"})

    def test_rejects_dns_failure(self):
        with patch("engine.security.socket.getaddrinfo", side_effect=socket.gaierror("not found")):
            with self.assertRaises(TargetBlocked):
                validate_request_target("https://erp.example.com/", {"erp.example.com"})

    def test_rejects_empty_dns_response(self):
        with patch("engine.security.socket.getaddrinfo", return_value=[]):
            with self.assertRaises(TargetBlocked):
                validate_request_target("https://erp.example.com/", {"erp.example.com"})


if __name__ == "__main__":
    unittest.main()
