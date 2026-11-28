# Live browser observation and AI execution

## Intended workflow

1. Observe the configured project URL in an isolated Chromium session.
2. Collect a sanitized page title, URL, visible text and visible interactive controls.
3. Send that observation plus the user's instruction to the AI planner.
4. Validate the generated plan against Test Spec v1 and the project's approved host list.
5. Queue a one-time task or save a reusable test draft.
6. Execute queued work in the dedicated Playwright worker.
7. Preserve WebM video, pointer/click overlay, screenshots and step timing as run evidence.

## Observation safety

The observer uses fixed, read-only Playwright inspection. It does not execute model-generated JavaScript, collect input values, passwords, hidden fields, cookies or browser storage. Email-like strings, bearer tokens and long secret-like values are redacted before the observation is sent to the AI provider.

Every HTTP request is checked against the project's approved hostname list and public-IP policy. This is not a substitute for network-level egress controls. Run browser workers in isolated containers with restricted outbound networking.

The observer opens the project's configured application URL in a new unauthenticated browser context. Authenticated application sessions and customer-local/private applications require the separately scoped local-agent and credential-vault milestones; the observer does not bypass login or reuse a user's existing browser session.

## Trusted policy in the first execution milestone

Routine actions can run unattended when the project is in development or staging and the plan is valid. Explicitly requested confirm/approve/validate/post/submit actions may run in those non-production environments. Payment, deletion, cancellation, external messaging and other high-impact actions remain blocked pending explicit workspace-level authorization. Sensitive actions not clearly requested in the user's instruction are not run.

Production projects are not eligible for unattended sensitive actions. This is an initial conservative policy; workspace-specific grants and audit controls will be added before broad multi-tenant production use.

## Operational requirements

The API/worker environment needs the Playwright Python package and Chromium binary. Install Chromium with:

```bash
python -m playwright install --with-deps chromium
```

Start the Django API and the dedicated browser worker separately. The worker must run in a restricted container/VM, not with unrestricted access to internal infrastructure.

## Current limitations

- The first observer uses an unauthenticated remote browser session.
- The first AI task queue reuses immutable TestCase/TestVersion records for run traceability; a dedicated task entity and richer task history are follow-up work.
- Live streaming/WebSocket browser viewing, authenticated session enrollment, local-agent execution, encrypted credential vault, and configurable workspace action grants are not part of this milestone.
