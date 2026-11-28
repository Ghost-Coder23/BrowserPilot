# BrowserPilot AI planning and trusted execution policy

## Product behavior

BrowserPilot supports both AI-generated reusable tests and one-time browser tasks.
A user describes a workflow in plain language. The AI planner proposes a versioned
Test Spec v1 action sequence; Playwright remains the only browser executor.

The first AI milestone is a **plan-and-review API**, not autonomous execution.
It is deliberately separated from the execution queue so an unverified model
response can never directly control a browser.

## Trusted approval policy

The workspace policy is `trusted`. Routine, explicitly authorized workflows are
intended to run without per-step confirmation. Trusted mode does not bypass:
- project hostname allowlists and HTTPS restrictions;
- workspace membership and role permissions;
- supported-action schema validation and locator uniqueness checks;
- environment restrictions, credential scope, and execution quotas;
- explicit gates for high-impact actions.

The planner classifies steps whose visible labels or values indicate confirm,
approve, validate, post, submit, pay, delete, remove, cancel, or send. These are
returned in `sensitive_steps`. They are not eligible for unattended execution
until the workspace has explicitly authorized that category of action. This
classification is a conservative heuristic, not a complete security boundary.

## API

`POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/plan/`

Request:

```json
{
  "instruction": "Open Purchases and create a purchase order",
  "mode": "task",
  "page_context": "Optional sanitized visible DOM/accessibility context"
}
```

Response contains a validated `spec`, questions for missing information,
sensitive-step metadata, an `eligible_for_trusted_execution` flag, and `execution_available: false` until the live browser task runner is integrated. `mode` is either
`task` (one-time task) or `test` (reusable test).

The planner starts from the configured project URL. Page context should be
sanitized and limited to relevant visible UI/accessibility information. Do not
send passwords, session cookies, API keys, payment data, or unnecessary personal
information to the model.

## Provider configuration

Set `OPENROUTER_API_KEY` in the backend runtime environment. Optionally set
`BROWSERPILOT_AI_MODEL` (defaults to `openrouter/free`) and
`BROWSERPILOT_SITE_URL`. Never commit a real key. The backend makes provider
requests; the browser never receives the key.

## Current limitations

- The API generates and validates plans; it does not yet execute them.
- A live page-observation/browser-session service is still required to supply
  trustworthy page context and resolve selectors against the current page.
- The sensitive-action detector is heuristic and must not be treated as the
  sole authorization mechanism.
- Workspace-configurable approval grants, audit records, usage accounting,
  encrypted per-workspace credentials, and model fallback routing remain future work.
- Free model availability, latency, context limits, and output quality vary.
