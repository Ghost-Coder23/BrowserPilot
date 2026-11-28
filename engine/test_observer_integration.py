"""Real Chromium tests for safe, read-only page observation."""
import unittest
from playwright.sync_api import sync_playwright

from engine.observer import _redact, summarize_page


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


class ChromiumObserverIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def test_summarizes_visible_controls_without_reading_field_values(self):
        page = self.browser.new_page()
        page.set_content("""
            <h1>Purchases</h1>
            <a href="/purchase">Purchase Orders</a>
            <label for="supplier">Supplier</label>
            <input id="supplier" value="Private Supplier Name" />
            <label for="password">Password</label>
            <input id="password" type="password" value="private-password" />
            <button>New Order</button>
        """)
        result = summarize_page(page)
        self.assertEqual(result["title"], "")
        self.assertIn("Purchases", result["text"])
        names = [item["name"] for item in result["controls"]]
        self.assertIn("Purchase Orders", names)
        self.assertIn("New Order", names)
        self.assertIn("[sensitive field]", names)
        self.assertNotIn("Private Supplier Name", str(result))
        self.assertNotIn("private-password", str(result))
        page.close()


if __name__ == "__main__":
    unittest.main()
