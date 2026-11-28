# Test Authoring API

BrowserPilot stores editable test drafts separately from published snapshots. Every test belongs to one project and workspace.

## Endpoints

All routes require an authenticated user and workspace membership.

- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/` — list tests
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/` — create a draft
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/{test_id}/` — retrieve a test
- `PATCH /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/{test_id}/` — update its draft
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/{test_id}/publish/` — publish a new immutable version
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/{test_id}/versions/` — list published versions
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/tests/{test_id}/archive/` — archive a test while retaining all published versions

Owners, admins, developers and business members can author tests. Viewers can read only. Project and workspace scope are checked server-side.

## Test spec schema v1

A draft contains a JSON object with `schema_version: 1` and an ordered `steps` array.

```json
{
  "schema_version": 1,
  "steps": [
    {
      "id": "step-1",
      "action": "navigate",
      "url": "https://staging.example.com",
      "wait_until": "domcontentloaded",
      "timeout_ms": 30000
    },
    {
      "id": "step-2",
      "action": "click",
      "locator": {
        "strategy": "role",
        "value": "button",
        "name": "Sign in"
      }
    },
    {
      "id": "step-3",
      "action": "fill",
      "locator": {
        "strategy": "label",
        "value": "Email"
      },
      "value": "qa@example.com"
    }
  ]
}
```

Supported actions: `navigate`, `click`, `fill`, `select`, `check`, `uncheck`, `hover`, `press`, `scroll`, `wait`, `assert_visible`, `assert_text`, `assert_url`, `assert_value`, and `screenshot`.

Supported locator strategies: accessible `role`, `label`, `placeholder`, `test_id`, stable `css`, and `text`. A role locator includes a non-empty accessible `name`. The validator rejects unknown fields and actions, duplicate step IDs, invalid timeouts, and malformed locators. Arbitrary JavaScript is never part of the protocol.

## Version rules

- Draft edits only change `draft_spec` and test metadata.
- Publishing copies the current validated draft into a new numbered `TestVersion`.
- Published version records are not exposed to update or delete endpoints; title, description and spec are snapshotted.
- Editing a draft after publication marks the test as Draft while retaining the previous version.
- A test with any published version cannot be deleted through the API; archive it instead.
- Archived tests are read-only and cannot be published again.
- A future execution must pin one exact version ID; it must never execute a moving draft.

## Current milestone boundary

This API and the Test Library UI save and publish definitions. They do not yet launch Playwright, generate steps with an AI provider, record browser actions, or validate a live application. Those are subsequent milestones.
