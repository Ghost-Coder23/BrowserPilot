"""Real Chromium integration coverage for the BrowserPilot step executor.

These tests use an in-memory page, so they need no public app, domain, credentials,
or network access. They validate that Chromium launches and the engine's core
locator/action/assertion/screenshot path works against a real browser.
"""
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from engine.executor import _execute_step, execute_test


class ChromiumStepExecutorIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch(headless=True)
        except Exception:
            cls.playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 800})
        self.page = self.context.new_page()
        self.page.set_content(
            """
            <!doctype html>
            <html>
              <body>
                <label for="user">Username</label>
                <input id="user" />
                <button type="button" onclick="document.querySelector('[role=status]').textContent =
                  'Welcome ' + document.querySelector('#user').value">Submit</button>
                <div role="status" aria-label="Result"></div>
              </body>
            </html>
            """
        )
        self.artifacts = Path(tempfile.mkdtemp(prefix="browserpilot-chromium-test-"))

    def tearDown(self):
        self.context.close()

    def test_chromium_video_recording_produces_webm_artifact(self):
        video_context = self.browser.new_context(
            record_video_dir=str(self.artifacts),
            record_video_size={"width": 1280, "height": 800},
        )
        video_page = video_context.new_page()
        video = video_page.video
        video_page.set_content("<html><body><h1>BrowserPilot video evidence</h1><button>Run step</button></body></html>")
        video_page.get_by_role("button", name="Run step").click()
        video_context.close()
        video_path = Path(video.path())
        self.assertTrue(video_path.is_file())
        self.assertGreater(video_path.stat().st_size, 0)
        self.assertEqual(video_path.suffix, ".webm")

    def test_secret_placeholder_is_injected_and_masked(self):
        from engine.executor import StepExecutionError

        _execute_step(
            self.page,
            {
                "id": "fill-secret",
                "action": "fill",
                "locator": {"strategy": "label", "value": "Username"},
                "value": "{{secret:odoo_username}}",
            },
            self.artifacts,
            set(),
            secrets={"odoo_username": "private-test-value"},
        )
        field = self.page.locator("#user")
        self.assertEqual(field.input_value(), "private-test-value")
        self.assertEqual(
            field.evaluate("(element) => getComputedStyle(element).webkitTextSecurity"),
            "disc",
        )
        with self.assertRaises(StepExecutionError):
            _execute_step(
                self.page,
                {
                    "id": "missing-secret",
                    "action": "fill",
                    "locator": {"strategy": "label", "value": "Username"},
                    "value": "{{secret:missing_alias}}",
                },
                self.artifacts,
                set(),
                secrets={},
            )

    def test_real_chromium_fill_click_assert_and_screenshot(self):
        _execute_step(
            self.page,
            {
                "id": "fill-user",
                "action": "fill",
                "locator": {"strategy": "label", "value": "Username"},
                "value": "BrowserPilot QA",
            },
            self.artifacts,
            set(),
        )
        _execute_step(
            self.page,
            {
                "id": "submit",
                "action": "click",
                "locator": {"strategy": "role", "value": "button", "name": "Submit"},
            },
            self.artifacts,
            set(),
        )
        _execute_step(
            self.page,
            {
                "id": "verify",
                "action": "assert_text",
                "locator": {"strategy": "role", "value": "status", "name": "Result"},
                "expected": "Welcome BrowserPilot QA",
            },
            self.artifacts,
            set(),
        )
        screenshot = _execute_step(
            self.page,
            {"id": "evidence", "action": "screenshot", "name": "chromium-smoke"},
            self.artifacts,
            set(),
        )
        self.assertEqual(screenshot["artifact"], "chromium-smoke.png")
        self.assertTrue((self.artifacts / screenshot["artifact"]).is_file())


class BrowserExecutionLifecycleIntegrationTests(unittest.TestCase):
    def test_failed_execution_still_finalizes_video_artifact(self):
        artifacts = Path(tempfile.mkdtemp(prefix="browserpilot-failed-run-"))
        result = execute_test(
            spec={
                "schema_version": 1,
                "steps": [{
                    "id": "missing-control",
                    "action": "assert_visible",
                    "locator": {"strategy": "label", "value": "A control that does not exist"},
                    "timeout_ms": 1000,
                }],
            },
            allowed_hosts=set(),
            artifacts_dir=artifacts,
            start_url=None,
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("execution.webm", result["artifact_names"])
        video_path = artifacts / "execution.webm"
        self.assertTrue(video_path.is_file())
        self.assertGreater(video_path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
