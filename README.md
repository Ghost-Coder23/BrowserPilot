# BrowserPilot

AI-powered browser testing and workflow automation by BC Labs.

BrowserPilot is being built to turn plain-English instructions into real browser workflows. The AI plans actions from the observed application interface; Playwright executes validated actions and records what happened.

## Product experience

- **Developer Mode:** structured test authoring, selectors, assertions, debugging and detailed execution evidence.
- **Business Mode:** describe a workflow in plain English, review the plan, run a one-time task or save a reusable test.
- Both modes share the same workspace, projects, permissions, execution engine and evidence.

## Current implementation

| Capability | Status |
|---|---|
| Next.js dashboard and Django API | Implemented |
| Authentication, workspaces and project management | Implemented |
| Versioned Test Library and structured Test Spec v1 | Implemented |
| Playwright Chromium worker | Implemented |
| Browser interaction recording | Implemented |
| Automatic WebM video with visible pointer/click rings | Implemented |
| Step timings, screenshots and artifact access | Implemented |
| OpenRouter AI planner using `openrouter/free` by default | Implemented |
| Live page observation of visible controls | Implemented |
| AI one-time task queue | Implemented |
| AI reusable test draft generation | Implemented |
| Environment-scoped encrypted credential vault and authenticated login replay | Implemented |
| Existing browser-profile reuse, MFA/SSO and persistent sessions | Planned |
| Customer local agent for private apps | Not yet implemented |
| Dockerfiles, PostgreSQL Compose stack and single-worker deployment guide | Added; clean VPS verification pending |
| Live WebSocket streaming, distributed workers and retries | Planned |

The observer uses a fresh isolated browser session. When it recognizes a login form and the selected environment has saved credentials, it signs in transiently to inspect the authenticated page. The execution worker repeats sign-in in its own fresh session before running the workflow. Existing browser profiles, MFA/SSO and local/private targets need later milestones.

## Architecture in use

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS |
| API/control plane | Django, Django REST Framework |
| Browser execution | Python, Playwright, Chromium |
| AI planning | OpenRouter API, validated JSON action plans |
| Database | SQLite for local development; PostgreSQL supported |
| Evidence | Local filesystem with authenticated artifact endpoints |

Celery/Redis, Django Channels/WebSockets, S3 storage, smart multi-provider routing and local-agent deployment are architecture targets, not yet active runtime dependencies. Some dashboard areas still use illustrative prototype data.

## AI execution flow

1. Inspect the selected environment URL in an isolated Chromium browser.
2. If a recognizable login form and saved credentials are available, the backend observer signs in transiently and captures both login-page and authenticated-page controls.
3. Send the instruction, sanitized page summaries and credential alias names—but never credential values—to the configured AI provider.
4. Validate the response against Test Spec v1, the environment policy and the project hostname allowlist.
5. Queue an authorized one-time task or save a reusable test draft.
6. Execute in a fresh browser session: replay login using encrypted environment credentials, perform the requested workflow, and capture video, cursor/click indicators, screenshots and step results.

The model never executes arbitrary JavaScript, Python or shell commands.

## Trusted execution policy

The selected default is **trusted**: routine, validated workflows can run without per-step confirmation. The first release still blocks high-impact actions such as payments, deletion, cancellation and external messaging until explicit workspace authorization grants exist. Create/save/confirm/approve/validate/post/submit actions must be explicitly requested and are restricted to development/staging for unattended execution. Sensitive actions are not run unattended in production.

## Security and privacy

- Workspace membership and role checks protect API operations and artifacts.
- Browser navigation and subresource requests are checked against approved project hosts.
- Page observation never reads input values, passwords, hidden fields, cookies or browser storage; it can fill a recognizable login form with encrypted credentials held server-side.
- The observer and worker decrypt credentials transiently in backend memory. The AI provider receives only alias names and sanitized page summaries, never credential values.
- Visible page context is sent to the configured AI provider; use synthetic test data and avoid sensitive pages unless provider data-sharing is permitted.
- Application-level DNS checks are not a substitute for container/VM network egress restrictions. Before accepting arbitrary user-supplied targets, enforce host-level egress restrictions for browser workers. The Compose network is a deployment baseline, not a complete hostile-target sandbox.

## Setup and documentation

- [Africa hybrid launch and monetization plan](docs/commercial-launch-plan.md)
- [30-day private pilot playbook](docs/private-pilot-playbook.md)
- [Pilot outreach and qualification kit](docs/pilot-outreach-kit.md)
- [Architecture](docs/architecture.md)
- [AI execution workflow](docs/ai-execution.md)
- [Live browser execution and security](docs/live-browser-execution.md)
- [Browser worker guide](engine/README.md)
- [Single-VPS Docker deployment guide](docs/deployment.md)
- [Backend setup](backend/README.md)
- [Frontend setup](frontend/README.md)

For local development, install the Python dependencies and Chromium, migrate the database, provision a Django user, run the Django API and Next.js frontend, and start `python manage.py run_browser_worker` in a separate backend process. The API also needs Chromium installed for the live observer endpoint. For a single-VPS pilot, use the Docker Compose setup in [deployment.md](docs/deployment.md). Container builds and Compose validation are now part of CI; a clean VPS deployment and real Odoo workflow have not yet been verified.

## Branch policy

All implementation work is on `develop`. `main` remains reserved for reviewed, tested releases.
