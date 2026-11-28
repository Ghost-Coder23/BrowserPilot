# Project Management — Product and API Contract

This document defines the first project-management workflow. The current frontend is a prototype: project records are held in React state and are not persisted. The API and database described here are the implementation contract for the backend phase.

## Product flow

1. A workspace member opens **Projects** and chooses **New project**.
2. They provide a project name, application URL, environment, optional description, and additional allowed hostnames.
3. BrowserPilot validates the URL and creates a project in the active workspace.
4. Opening a project shows its URL, environment, and configured hostnames.
5. Test cases, suites, executions, schedules, and agents will be associated with a project in subsequent workflows.

## Project fields

| Field | Requirement | Notes |
| --- | --- | --- |
| name | Required, 1–80 characters | Unique within a workspace, case-insensitive |
| description | Optional, up to 500 characters | Plain text; do not render as trusted HTML |
| application_url | Required absolute HTTP(S) URL | Store normalized URL; reject credentials in URL |
| environment | Required enum | development, staging, production |
| allowed_hosts | Required list | Normalized hostnames; application URL hostname must be included |
| created_by | Server assigned | Authenticated user |
| workspace | Server assigned | Never accept workspace ownership from an untrusted client |

## Environment model

A project may eventually have multiple environments rather than only one environment field. Each environment should have its own base URL, allowed hostnames, secret references, and safety policy. Production should be restricted by default.

Suggested entity relationship:

- Workspace has many Projects.
- Project has many Environments.
- Project has many TestDefinitions and TestSuites.
- TestExecution references an immutable TestDefinition version and one Environment.
- BrowserAgent is registered to a workspace and receives only explicitly authorized jobs.

## API contract (planned)

- `GET /api/v1/projects` — list projects visible to the authenticated user in the active workspace.
- `POST /api/v1/projects` — create a project.
- `GET /api/v1/projects/{project_id}` — retrieve project details.
- `PATCH /api/v1/projects/{project_id}` — update project metadata.
- `GET /api/v1/projects/{project_id}/environments` — list environments.
- `POST /api/v1/projects/{project_id}/environments` — add an environment.

All endpoints require authentication and workspace membership. Enforce tenant scoping in Django querysets/services, not only in the UI. Use UUID identifiers, server-side validation, audit events for security-sensitive changes, and pagination for list endpoints.

## Browser target security requirements

The frontend's allowed-host field is informational until the backend enforcement is implemented. It must never be treated as a security boundary by itself.

Before any browser worker navigates to a target:

- Resolve and validate every hostname and IP address; reject loopback, link-local, private, multicast, reserved, and cloud metadata destinations unless a tightly controlled self-hosted policy explicitly permits them.
- Revalidate redirects and every new navigation/request, not just the initial URL.
- Apply network-level egress controls in the worker/container as well as application-level checks.
- Prevent DNS rebinding and validate the resolved destination at connection time.
- Permit only explicitly configured schemes and ports.
- Do not allow credentials embedded in URLs.
- Record the authorized target and policy decision in the execution audit trail.

Production environments should be disabled for browser execution by default. Destructive actions, external messages, payments, and record mutations require explicit workspace authorization and, where configured, approval.

## Current prototype limitations

- Creating a project updates only in-memory frontend state; a page refresh resets it.
- The form validates the URL and automatically adds its hostname to the allowlist.
- The additional hostnames are not yet enforced by a browser worker.
- The project list currently contains illustrative sample records.
- No browser session or test execution can be started from this project screen yet.
