# BrowserPilot AI planning and trusted execution

## Product behavior

BrowserPilot supports both one-time AI browser tasks and reusable AI-generated tests.
The AI planner proposes a versioned Test Spec v1 action sequence. Playwright remains
the only browser executor; model-generated code is never executed.

## Live observe → plan → execute

1. `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/observe/`
   opens the configured project URL in an isolated Chromium context and returns a
   sanitized summary of visible page text and controls.
2. `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/plan/`
   uses supplied page context or automatically observes the project before asking
   OpenRouter to generate a plan.
3. In one-time task mode, `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/execute/`
   revalidates the submitted Test Spec and trusted-action policy, creates an immutable
   task version and queues an execution run.
4. The existing `run_browser_worker` process opens the project's configured start URL,
   executes steps sequentially, and records WebM video, visible pointer/click rings,
   screenshots, step timing and results.
5. The frontend polls the run detail endpoint and presents the recorded video and
   step-level results. Reusable-test mode saves a draft in the Test Library instead.

One-time tasks are currently represented internally as immutable TestCase/TestVersion
records so they reuse the same execution queue and evidence pipeline. A dedicated
AI task model and separate task history are planned follow-up work.

## Trusted approval policy

The workspace's selected policy is `trusted`: routine workflows can be queued
without per-step confirmation when the project is active and the plan passes
validation. This first release applies additional restrictions:

- Explicitly requested create/save/confirm/approve/validate/post/submit actions can run
  unattended in development and staging.
- A business-commit action that was not explicitly requested is blocked.
- Payment, refund, delete, remove, cancel, send, email, transfer and withdrawal
  actions are blocked until explicit workspace authorization grants exist.
- Sensitive actions are not allowed unattended in production.
- Click/check/press steps using opaque CSS selectors are blocked under trusted execution; use semantic locators so BrowserPilot can assess the control intent.
- The same action policy is re-applied when a reusable Test Library version is queued, not only for one-time AI tasks.
- Project host allowlists, active project status, workspace membership, role
  permissions, supported action schema and locator uniqueness are enforced.

These checks are a conservative initial policy, not a complete authorization
system. Workspace-level grants, audit records and policy configuration must be
completed before broad multi-tenant production use.

## Provider configuration

Set `OPENROUTER_API_KEY` in the backend runtime environment. Optionally set
`BROWSERPILOT_AI_MODEL` (defaults to `openrouter/free`) and
`BROWSERPILOT_SITE_URL`. Never commit a real key. The backend makes provider
requests; the browser never receives the key.

## Page data and privacy

The observer uses fixed read-only DOM inspection and does not collect input values,
passwords, hidden fields, cookies or browser storage. It redacts email-like strings,
bearer tokens and long secret-like values. The visible page summary is sent to the
configured AI provider when planning. Use test accounts and synthetic data; avoid
observing pages containing sensitive customer or financial information unless your
provider/data-sharing policy permits it.

## Browser runtime requirements

The backend runtime needs the Playwright Python package and Chromium binary.
Install with:

```bash
python -m playwright install --with-deps chromium
```

Run Django API and `python manage.py run_browser_worker` as separate processes.
The worker must run in a restricted container/VM with outbound network policy
blocking private, loopback, link-local, metadata-service and internal ranges.
Application-level DNS checks alone cannot eliminate DNS rebinding races.

## Current limitations

- Remote observer and worker use fresh isolated browser contexts. Saved credentials can
  be injected into login form fields, but existing browser profiles, MFA/SSO and
  persistent authenticated sessions are not supported yet.
- Local/private applications require the separately scoped local-agent milestone.
- Live browser streaming/WebSockets, workspace action grants, distributed workers,
  cancellation, retry policies and richer task history remain future work.


## Authenticated environments and credential vault

Project environments have independent URLs and credential sets. Select an environment when planning and queueing an AI task. The planner receives only credential alias names, never values. The backend observer decrypts credentials transiently in server memory to sign in and inspect the authenticated page; it clears that temporary mapping after observation. The AI provider receives only the login-page and authenticated-page summaries plus alias names. The worker independently decrypts the selected environment credentials for the actual execution and resolves placeholders such as `{{secret:odoo_username}}` in memory.

The credential vault uses Fernet authenticated encryption. Configure `BROWSERPILOT_VAULT_KEY` in both API and worker processes, keep it outside source control and the database, and maintain a secure backup. The vault API returns metadata only. Missing aliases are rejected before queueing. Runtime errors are redacted from persisted execution messages.

The executor applies Chromium `-webkit-text-security: disc` styling to fields filled from secret placeholders so the entered characters are obscured in video and screenshots. This is a visual masking measure, not a substitute for avoiding sensitive page content in recordings; applications may display submitted usernames elsewhere after login. Use synthetic accounts and review artifacts before sharing them.

This milestone does not import an existing user browser profile or reuse a logged-in Chrome session. The observer can sign in using environment-scoped credentials to inspect the authenticated application, then the generated plan includes login steps so the worker can reproduce sign-in in its own fresh session before performing the requested workflow. MFA, CAPTCHA, SSO flows, persistent browser sessions and private-network access require separate support.
