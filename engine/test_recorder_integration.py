"""Real Chromium coverage for BrowserPilot's interaction recorder."""
import unittest
from playwright.sync_api import sync_playwright
from engine.recorder import BrowserRecorder


class ChromiumRecorderIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def test_records_semantic_click_and_redacted_fill(self):
        page = self.browser.new_page()
        recorder = BrowserRecorder(page, allowed_hosts={"example.com"})
        page.set_content("""
            <label for="username">Username</label>
            <input id="username" />
            <button type="button">Continue</button>
        """)
        page.get_by_label("Username").fill("private-value")
        page.get_by_role("button", name="Continue").click()
        steps = recorder.drain()
        self.assertEqual([step["action"] for step in steps], ["fill", "click"])
        self.assertEqual(steps[0]["value"], "{{REPLACE_ME}}")
        self.assertEqual(steps[1]["locator"]["strategy"], "role")
        self.assertEqual(len({step["id"] for step in steps}), len(steps))
        page.close()

    def test_blocks_requests_outside_project_allowlist(self):
        page = self.browser.new_page()
        BrowserRecorder(page, allowed_hosts={"example.com"})
        with self.assertRaises(Exception):
            page.goto("https://outside.example.net", timeout=3000)
        page.close()


if __name__ == "__main__":
    unittest.main()
