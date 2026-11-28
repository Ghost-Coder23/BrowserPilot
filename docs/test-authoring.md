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

## Execution milestone

The local Playwright worker is now available as a separate process. A run request pins an exact published version, creates a queued execution record, and is claimed by `python manage.py run_browser_worker`. The worker launches a fresh Chromium context, executes the validated actions in order, stops on the first failed step, stores a structured result, requested/failure screenshots, and a full-session WebM video under `MEDIA_ROOT/browserpilot-runs/{run_id}`, and marks the run passed or failed. Video capture starts automatically for every execution; the saved `execution.webm` is included in the run's artifact list. Run details and artifact downloads are workspace-authenticated.

The Test Library can queue a run and polls its status while queued/running. Install Chromium with `python -m playwright install chromium` before starting the worker. See [the engine guide](../engine/README.md).

This is a single-process local development worker. Distributed scheduling, worker heartbeats, cancellation, retries, WebSocket streaming, browser traces, AI step generation, and autonomous recording remain future work. Network-level egress restrictions are mandatory before running untrusted workloads; the application-level DNS check alone cannot eliminate DNS rebinding races.


## Browser recording foundation

The Playwright recording engine and recording-import endpoint are now implemented. See [Browser Recording](browser-recording.md) for supported captured actions, privacy behavior, allowlist enforcement and the draft import API. This is the recording core only: a hosted interactive browser session and dashboard recording controls are still required before end users can record directly inside BrowserPilot.


## Execution video evidence

Every Playwright execution records the Chromium viewport (1440×900) to a WebM video using Playwright's native context video recorder. A lightweight in-page overlay renders a visible pointer and animated click ring over the recorded viewport; it does not intercept page input. Each step result includes approximate `video_start_ms` and `video_end_ms` offsets relative to recording start. The Test Library displays these offsets as clickable step rows, allowing a reviewer to seek the video to the selected step. Timing is approximate because browser video frames are encoded asynchronously. The worker closes the browser context before finalizing the video as `execution.webm`; the filename is included in `result.artifact_names`. The authenticated execution artifact endpoint serves `video/webm` and supports HTTP byte-range requests so browser players can seek. Video is retained alongside screenshots under the run-specific media directory. Treat recordings as sensitive evidence: application content visible in the browser may contain customer data, so access remains workspace-authenticated and retention controls are required before production rollout.
