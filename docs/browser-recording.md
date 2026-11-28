# Browser Recording

BrowserPilot's recorder is trusted Playwright instrumentation. It attaches to an existing Playwright page, observes semantic user interactions, and converts them into the version 1 test protocol. It does not accept or execute JavaScript supplied by a user or an AI model.

## Capture policy

- Captures navigation, clicks, text-field changes, select changes, checkbox/radio changes, Enter presses and coarse scroll actions.
- Prefers data-testid/data-test, accessible role and name, associated labels, placeholders, then a stable element ID.
- Does not capture passwords, email addresses, telephone numbers, payment fields, OTPs, tokens or fields identified as sensitive.
- Typed values are represented as {{REPLACE_ME}}; sensitive values as {{REDACTED}}. Replace placeholders with safe test data in the draft editor.
- Captured actions are drafts only. Recording import never publishes a test version.
- The import API enforces workspace membership, authoring roles, project scope, schema validation and the project's exact hostname allowlist.

## Engine integration

    from playwright.sync_api import sync_playwright
    from engine.recorder import BrowserRecorder

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        recorder = BrowserRecorder(page, allowed_hosts={"erp.example.com"})
        page.goto("https://erp.example.com")
        # The user performs the workflow in this page.
        recorded_steps = recorder.drain()
        browser.close()

Install Playwright's browser binary with python -m playwright install chromium. The recorder is an engine component, not a remote session manager. A future hosted recording experience needs a visible remote-browser transport (for example, a streamed browser session) or the Windows local agent; this commit does not claim to provide that transport.

## Import API

POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/recordings/import/

    {
      "title": "Recorded login workflow",
      "events": [
        {"action": "navigate", "url": "https://erp.example.com/login"},
        {"action": "fill", "locator": {"strategy": "label", "value": "Username"}, "value": "{{REPLACE_ME}}"},
        {"action": "click", "locator": {"strategy": "role", "value": "button", "name": "Sign in"}}
      ]
    }

The response is a normal editable TestCase draft with a validated draft_spec. No published version is created.
