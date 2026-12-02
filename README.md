# BrowserPilot

<p align="center">
  <strong>AI-assisted browser testing, from plain-English intent to reproducible evidence.</strong>
</p>

<p align="center">
  Turn a browser workflow into a structured test, run it with Playwright, and keep the screenshots, video, and step-by-step results.
</p>

<p align="center">
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/backend-ci.yml"><img alt="Backend CI" src="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/backend-ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/frontend-ci.yml"><img alt="Frontend CI" src="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/frontend-ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/container-ci.yml"><img alt="Container CI" src="https://github.com/Ghost-Coder23/BrowserPilot/actions/workflows/container-ci.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Ghost-Coder23/BrowserPilot?style=social"></a>
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/network/members"><img alt="GitHub forks" src="https://img.shields.io/github/forks/Ghost-Coder23/BrowserPilot?style=social"></a>
</p>

<p align="center">
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/stargazers">Star the project</a> ·
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/fork">Fork and experiment</a> ·
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/subscription">Watch updates</a> ·
  <a href="https://github.com/Ghost-Coder23/BrowserPilot/issues/new/choose">Contribute or report a bug</a>
</p>

BrowserPilot is an AI-assisted browser testing project from **BC Labs**. It is being built to help developers and teams describe a web workflow in ordinary language, turn that intent into a validated test, execute it in a real Chromium browser, and inspect what happened.

The goal is not to let an AI run arbitrary code in your browser. BrowserPilot uses structured, validated test actions and a Playwright worker, then captures execution evidence you can inspect and debug.

> **Project status:** Active development. The core dashboard, API, structured test library, AI planning flow, Chromium execution worker, and evidence capture are implemented. This is an early-stage project, not yet a hardened production SaaS. See [current status and limitations](#project-status).

## Why BrowserPilot?

Browser testing often involves repetitive setup, brittle scripts, and evidence scattered across screenshots, logs, and browser sessions.

BrowserPilot is designed to bring those pieces together:

- **Describe the workflow:** start with a plain-English instruction.
- **Observe the application:** inspect visible page controls and build context for planning.
- **Create a structured test:** validate the proposed actions before execution.
- **Run in a real browser:** execute with Playwright and Chromium.
- **Keep the evidence:** review screenshots, video, step results, and timings.
- **Reuse the work:** save a successful workflow as a versioned test.

## What it looks like

> **Demo and screenshots coming next:** we are preparing a verified end-to-end walkthrough. We will publish real product captures here rather than mockups.

Want to help shape BrowserPilot? Browse the [open issues](https://github.com/Ghost-Coder23/BrowserPilot/issues) or start with [Contributing](CONTRIBUTING.md).

## Key capabilities

| Capability | Current state |
|---|---|
| Next.js dashboard and Django REST API | Implemented |
| Authentication, workspaces, memberships and projects | Implemented |
| Versioned Test Library and structured Test Spec v1 | Implemented |
| Playwright Chromium execution worker | Implemented |
| Browser interaction recording | Implemented |
| WebM video, screenshots, pointer/click indicators | Implemented |
| Step-level results and execution timings | Implemented |
| OpenRouter AI planning (openrouter/free default) | Implemented |
| Live observation of visible page controls | Implemented |
| AI one-time task queue | Implemented |
| AI-generated reusable test drafts | Implemented |
| Environment-scoped encrypted credential vault | Implemented |
| Test suites with explicit version ordering | Implemented |
| Multi-worker distributed execution and automatic retries | Planned |
| Live WebSocket execution streaming | Planned |
| Local agent for private/LAN applications | Planned |
| MFA/SSO and persistent browser profiles | Planned |

Some dashboard areas still contain illustrative prototype data. Do not assume every screen represents a completed production feature.

## How it works

1. **Connect a project environment.** Configure the target URL and allowed hostnames.
2. **Observe the page.** BrowserPilot opens an isolated Chromium session and summarizes visible controls.
3. **Ask for a workflow.** Describe the task you want to test in plain language.
4. **Plan and validate.** The AI returns a structured action plan. The backend validates it against the supported Test Spec, environment policy, and hostname allowlist.
5. **Execute.** The worker runs the approved actions in a fresh browser session.
6. **Review evidence.** Inspect the video, screenshots, step outcomes, and timings.
7. **Save and reuse.** Turn a successful workflow into a reusable, versioned test.

The AI does not execute arbitrary JavaScript, Python, or shell commands.

## Architecture

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS |
| API and control plane | Django, Django REST Framework |
| Browser automation | Python, Playwright, Chromium |
| AI planning | OpenRouter API with validated structured output |
| Database | SQLite for local development; PostgreSQL for deployment |
| Evidence | Filesystem storage behind authenticated artifact endpoints |
| Deployment | Docker Compose |

The current deployment is a single-server MVP with one sequential browser worker. Celery/Redis, WebSockets, distributed workers, and object storage are not current runtime dependencies.

## Getting started

The easiest documented deployment path today is the single-VPS Docker Compose setup.

1. Read the [deployment guide](docs/deployment.md) for server requirements, environment variables, startup, and operations.
2. Copy .env.production.example to .env and generate unique secrets as described in the guide.
3. Start the Compose services and create the initial Django superuser.
4. Sign in to the dashboard, create a workspace and project, and configure a development or staging environment.

**Important:** the deployment guide describes an MVP deployment. A clean VPS deployment and a complete real-world Odoo workflow have not yet been verified. Local development instructions are available in the [backend README](backend/README.md) and [frontend README](frontend/README.md).

## AI provider configuration

BrowserPilot currently integrates with OpenRouter and uses openrouter/free as the default model setting. Configure OPENROUTER_API_KEY in your private environment file to enable AI planning.

Keep API keys out of source code, screenshots, issue reports, and commits. Never commit your real .env file.

## Security model and responsible use

BrowserPilot is being developed with explicit execution boundaries:

- Workspace membership and role checks protect project operations and evidence.
- Browser navigation and subresource requests are checked against project-approved hosts; DNS answers are rejected if any address is not globally routable.
- Credentials are stored in an environment-scoped encrypted vault and decrypted transiently by the backend/worker.
- The AI provider receives sanitized page summaries and secret alias names, not saved credential values.
- Routine validated workflows can run under the configured trusted policy; high-impact actions such as payments, deletion, cancellation, and external messaging remain restricted.
- Use dedicated development or staging systems and synthetic data while evaluating the project.

**Network isolation is not complete.** Application-level hostname and DNS checks are not a substitute for host-level egress firewall rules. Before exposing BrowserPilot to untrusted users or arbitrary target URLs, isolate browser workers and block loopback, private, link-local, cloud metadata, and internal service ranges at the network boundary.

Do not use production credentials or allow unattended sensitive production actions. Review the [AI execution workflow](docs/ai-execution.md), [live browser execution and security](docs/live-browser-execution.md), and [deployment guide](docs/deployment.md) before running real workflows.

## Documentation

- [Architecture](docs/architecture.md)
- [AI execution workflow](docs/ai-execution.md)
- [Live browser execution and security](docs/live-browser-execution.md)
- [Browser worker guide](engine/README.md)
- [Single-VPS deployment guide](docs/deployment.md)
- [Render deployment guide](docs/render.md)
- [Backend development](backend/README.md)
- [Frontend development](frontend/README.md)
- [Africa hybrid launch and monetization plan](docs/commercial-launch-plan.md)
- [Private pilot playbook](docs/private-pilot-playbook.md)
- [Pilot outreach and qualification kit](docs/pilot-outreach-kit.md)

## Project status

BrowserPilot is under active development. The core path from AI-assisted planning to structured test execution and evidence capture is implemented, and CI checks the backend, frontend, and container build.

Before recommending it for production or inviting external customers, the project still needs:

- A complete clean-install walkthrough on a fresh machine and a full staging-app end-to-end test.
- A deeper security review of workspace isolation, authentication, secret handling, evidence privacy, and high-impact actions.
- Host-level network egress controls for browser workers. Application-level URL/DNS checks have been strengthened, but they do not close DNS rebinding races.
- Multi-worker lease ownership, cancellation, automatic retries, and recovery from hung jobs beyond the current single-worker heartbeat recovery.
- Verified backup and restore procedures for PostgreSQL, evidence files, and the vault key.
- Removal or clear labeling of remaining prototype dashboard data.

We prefer honest status reporting over claiming features are production-ready before they have been verified.

## Roadmap

The near-term priorities are:

1. Make local installation and first-run onboarding straightforward.
2. Complete end-to-end testing against a dedicated staging application.
3. Improve security isolation and worker reliability.
4. Add polished demo workflows, screenshots, and contributor documentation.
5. Prepare a small, controlled pilot before expanding deployment and scaling features.

Ideas, feedback, and reproducible bug reports are welcome in [GitHub Issues](https://github.com/Ghost-Coder23/BrowserPilot/issues).

## Contributing

We want BrowserPilot to benefit from developers, testers, and automation enthusiasts.

A good first contribution could be:

- Improving setup instructions or troubleshooting.
- Adding tests for serializers, API permissions, or execution edge cases.
- Improving accessibility and usability in the dashboard.
- Adding safe, reusable browser test examples.
- Reporting reproducible bugs with sanitized logs and steps.

Before opening a pull request:

1. Search existing issues and pull requests to avoid duplicate work.
2. Open an issue for significant changes.
3. Keep changes focused and include tests where practical.
4. Never include real credentials, personal data, customer URLs, or unredacted execution evidence.

The repository's active development branch is `main`. Contributors should create focused branches in their own forks and open pull requests targeting `main`. The maintainer develops directly on `main`.

## Support the project

If BrowserPilot looks useful:

- **Star** the repository to bookmark it and help others discover it.
- **Fork** it and experiment with your own workflows.
- **Open an issue** when you find a reproducible bug.
- **Watch the repository** to follow releases and development activity.
- **Contribute** documentation, tests, fixes, or examples.

If you want to support the project, the most useful first steps are to star it, watch releases, try the setup, and share a concrete issue or improvement. Please only fork when you intend to explore, customize, or contribute.

## License

BrowserPilot is released under the [MIT License](LICENSE). You may use, copy, modify, merge, publish, distribute, sublicense, and sell copies of the software, subject to the license terms and notice requirements.

---

Built by **BC Labs**.
