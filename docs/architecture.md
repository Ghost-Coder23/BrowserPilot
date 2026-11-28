# BrowserPilot — Architecture Baseline

## 1. Product shape

BrowserPilot is a multi-workspace browser testing platform for developers, QA teams, and business users. It has one application and one permission model, with Developer Mode and Business Mode as different workspace experiences.

## 2. System boundaries

### Control plane — Django modular monolith
Owns identity, organizations, workspaces, projects, environments, test definitions and immutable versions, run orchestration, provider configuration, credentials, usage, audit events, artifacts metadata, local-agent registration, and reporting APIs.

### Execution plane — Python workers
Runs Playwright in isolated browser sessions. Workers receive signed, scoped jobs; fetch a pinned test version; execute validated actions; upload evidence; and report structured events. The AI planner never directly controls the browser or emits arbitrary executable code.

### Frontend — Next.js
Provides the workspace, test builder, live run observation, reports, administration, and AI configuration. Secrets are submitted to the backend over authenticated TLS and are never read back by the frontend.

## 3. Core Django apps

- accounts: users, organizations, memberships, roles, invitations.
- workspaces: workspace settings, plans, limits, environments.
- projects: application targets, project membership, environment configuration.
- tests: test cases, immutable versions, steps, assertions, suites, dependencies.
- executions: run requests, scheduler, worker assignments, run events, retries, cancellation.
- agents: local-agent enrollment, heartbeat, capabilities, revocation.
- ai_gateway: providers, models, credentials, routing policies, fallbacks, usage.
- artifacts: screenshots, traces, videos, logs, signed download access, retention.
- audit: security-sensitive and administrative activity.

## 4. Test definition and execution

A test version is immutable once published. Every run references an exact version. Steps use a versioned structured action schema (navigate, click, fill, select, check, uncheck, hover, key press, scroll, wait, assert, screenshot). Locator preference is role/name, label, placeholder, test ID, stable CSS, text, and coordinates only as a last resort. Ambiguous locators fail safely.

Assertions are never weakened to obtain a passing result. UI healing creates a proposed version and must preserve the original intent; it never silently edits a published test.

## 5. AI Gateway

AI requests identify a task category and required capabilities. Smart routing evaluates complexity, input size, required structured output or vision capabilities, provider health, latency, and authorized budget. Workspace and user policies may constrain the router.

Credential ownership and billing source are explicit: user-owned key, workspace-owned key, or BC Labs platform credits. Fallback is automatic only among pre-authorized compatible providers and within the same authorized billing policy. The system must not silently switch billing ownership. Provider errors, model choice, retries, token usage, and estimated cost are recorded.

API credentials are encrypted with authenticated encryption. The encryption key is kept outside PostgreSQL (deployment secret/KMS). Plaintext secrets are never returned by API responses, written to browser storage, or included in logs/artifacts.

Cloud providers and local model endpoints are supported. Custom endpoints are subject to strict egress/SSRF controls. Local model capability declarations are checked before routing.

## 6. Scheduling and workers

The scheduler respects dependencies, workspace concurrency quotas, platform capacity, worker capabilities, and priority. Independent tests may run in parallel; dependent steps remain ordered. Retries are allowed only when the action is safe/idempotent or the run can be safely restarted from a known boundary.

Remote workers run in isolated containers. Local agents initiate authenticated outbound connections and receive scoped jobs; no inbound port is required on the customer's machine. Local agents do not expose arbitrary shell execution.

## 7. Observation and evidence

Users can observe run status, current step, URL (with sensitive values redacted), screenshots, logs, and artifacts. Browser takeover/manual interaction is not supported. Stop/cancel is permission-controlled. Evidence is stored locally in self-hosted deployments and in S3-compatible storage for SaaS; MinIO supports self-hosted object storage.

## 8. Security and safety

- Tenant isolation is enforced in querysets and service boundaries, not just UI filtering.
- RBAC controls workspace, project, credential, environment, and execution operations.
- Production targets are restricted by default.
- Destructive actions, payments, outbound messages, and data mutation require explicit environment policy/approval.
- Workers enforce URL allowlists, network egress rules, resource ceilings, timeouts, and browser sandboxing.
- Secrets and sensitive page data are redacted from screenshots and logs where configured.
- Local-agent credentials are unique, scoped, revocable, and rotated.
- All credential, permission, environment, and destructive-action changes are audited.

## 9. Initial repository layout

```text
BrowserPilot/
  frontend/       # Next.js application
  backend/        # Django API and control plane
  engine/         # reusable Playwright execution package
  local-agent/    # customer-side worker client
  infra/          # Docker Compose and deployment templates
  docs/           # architecture, protocols, decisions
```

## 10. Delivery sequence

1. Frontend design system and workspace shell.
2. Django project, authentication, workspace isolation, and API foundation.
3. Projects, environments, test definitions, immutable versions.
4. Playwright engine and deterministic local execution.
5. Execution queue, remote workers, events, evidence, and live observation.
6. AI Gateway, credential UI, smart routing, usage and fallback policies.
7. Local agent, self-hosted deployment, SaaS hardening, billing and plans.

Each milestone requires tests and a review before merging to main.
