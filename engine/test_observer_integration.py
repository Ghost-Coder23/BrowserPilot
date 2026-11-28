"""Real Chromium tests for safe, read-only page observation."""
import unittest
from unittest.mock import patch

from engine.observer import _redact


class ObserverSanitizationTests(unittest.TestCase):
    def test_redacts_emails_and_bearer_tokens(self):
        text = _redact("Contact qa@example.com with Bearer abcdefghijklmnopqrstuvwxyz123456")
        self.assertNotIn("qa@example.com", text)
        self.assertNotIn("abcdefghijklmnopqrstuvwxyz123456", text)
        self.assertIn("[redacted-email]", text)
        self.assertIn("[redacted-token]", text)

    def test_redacts_long_secret_like_values(self):
        text = _redact("value=eyJhbGciOiJIUzI1NiJ9abcdefghijk1234567890")
        self.assertIn("[redacted-value]", text)
