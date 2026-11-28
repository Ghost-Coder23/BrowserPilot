# BrowserPilot

AI-powered browser testing and workflow automation.

BrowserPilot turns plain-English instructions, recorded browser activity, and UAT documents into structured browser tests. It executes tests with Playwright, captures evidence, validates outcomes, and supports deterministic replay without requiring an AI call for every run.

## Product direction

BrowserPilot is designed as one workspace with two experiences:

- **Developer Mode** — test authoring, browser recording, selectors, assertions, debugging, test suites, and execution details.
- **Business Mode** — plain-English test creation, business workflows, approvals, readable results, and reports.

Both modes use the same projects, tests, execution engine, permissions, and evidence.

## Confirmed architecture

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Django, Django REST Framework |
| Browser automation | Playwright for Python |
| AI orchestration | Python, Pydantic |
| Background jobs | Celery, Redis |
| Database | PostgreSQL |
| Realtime updates | Django Channels, WebSockets |
| Artifact storage | Local filesystem for self-hosted; S3-compatible storage for SaaS |
| Deployment | Docker Compose initially |

The initial backend is a modular monolith with isolated browser execution workers. We are not starting with microservices or Kubernetes.

## AI architecture

- Platform, workspace, and user-level provider configuration.
- Customers may use their own API keys or authorized BC Labs platform credits.
- Self-hosted installations may use cloud providers and local models.
- API credentials are entered through the interface, encrypted server-side, and never returned to the browser after saving.
- Smart model routing selects a model based on task complexity, capability requirements, availability, and budget.
- Automatic fallback is allowed only to explicitly approved compatible providers and billing sources.
- Deterministic test replay does not require an AI request.

## Execution architecture

- Remote browser workers and customer-side local agents.
- Dependency-aware scheduling with sequential and parallel execution.
- Automatic concurrency management with administrator controls.
- Priority-based queues and platform-enforced resource ceilings.
- Live observation through status and screenshot updates. Users do not take over the browser session.
- Browser actions are validated structured instructions; the AI does not execute arbitrary code.

## Security principles

- Strict platform, workspace, and user isolation.
- Encrypted credentials and server-side secret handling.
- Signed worker jobs and authenticated local-agent connections.
- Browser sandboxing, resource limits, target allowlists, and network-level SSRF protection.
- Mask credentials and sensitive data in logs and screenshots.
- Production environments are restricted by default; destructive actions require explicit authorization.

## Development approach

Build the premium user interface and design system first, then implement the Django API and browser execution foundation in small tested increments. Keep changes on development branches and merge to `main` only after review.

## Status

Project initialized. Detailed implementation milestones and acceptance criteria will be maintained in `docs/architecture.md`.
