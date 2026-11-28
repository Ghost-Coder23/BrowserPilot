# BrowserPilot API

Django REST Framework control-plane API. The current backend slice provides JWT authentication, workspace membership, project CRUD, project environments, and workspace-scoped access control.

## Container deployment\n\nFor a single-VPS Docker deployment, use the root [deployment guide](../docs/deployment.md). The Compose stack runs PostgreSQL, the API, one sequential Playwright worker and the Next.js frontend. The API and worker share the same `BROWSERPILOT_VAULT_KEY` and media volume.\n\n## Local setup

Requires Python 3.11+. The example configuration uses SQLite so you can start without installing PostgreSQL. PostgreSQL is supported by setting `DATABASE_URL`.

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install --with-deps chromium
# Copy .env.example to .env, then replace DJANGO_SECRET_KEY with a long random value.
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The backend loads `.env` automatically. Never commit the real `.env` file. Keep `DJANGO_DEBUG=true` only for local development.

## Authentication

- `POST /api/v1/auth/token/` — username/password login.
- `POST /api/v1/auth/token/refresh/` — rotate refresh token.
- `POST /api/v1/auth/token/blacklist/` — revoke refresh token.
- `GET /api/v1/auth/me/` — current authenticated user.

Access tokens last 15 minutes; refresh tokens last 7 days and rotate. The Next.js BFF stores tokens in HttpOnly, SameSite=Lax cookies. The browser never receives the JWT values or stores them in localStorage. Use HTTPS in production so cookies are Secure.

Accounts are currently provisioned by an administrator; self-service registration and password reset are not exposed.

## API

- `GET /health/` — API and database health.
- `GET|POST /api/v1/workspaces/` — list memberships or create a workspace.
- `GET|POST /api/v1/workspaces/{workspace_id}/projects/`
- `GET|PATCH|DELETE /api/v1/workspaces/{workspace_id}/projects/{project_id}/`
- `GET|POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/environments/`

Project reads require workspace membership. Create/update/archive requires owner, admin, or developer. Delete requires owner or admin. New projects receive a default environment record automatically. Additional environment URLs must use an allowlisted hostname.

## Browser target safety boundary

The API rejects obvious localhost/private IP targets and stores an explicit hostname allowlist. This is only a syntactic guard, not a complete SSRF boundary. The execution worker must resolve DNS, reject non-public resolved addresses, revalidate redirects and subresource requests, defend against DNS rebinding, and enforce network egress restrictions. Do not run automation against arbitrary URLs until worker-side enforcement exists.

## Tests

```bash
python manage.py test workspaces projects tests_app executions engine ai_planner
python manage.py check
```

The live AI observer and Playwright task worker are available. The observer uses Chromium in the Django runtime, so Chromium must be installed on the API host as well as the worker host. AI planning requires `OPENROUTER_API_KEY`; `BROWSERPILOT_AI_MODEL` defaults to `openrouter/free`.


## Browser worker

Run `python manage.py run_browser_worker` as a separate process. It polls queued test and AI task runs. See [the engine guide](../engine/README.md) for worker isolation and security boundaries.

## AI endpoints

- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/observe/` — inspect the configured project URL.
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/plan/` — generate a validated plan using supplied or automatically observed page context.
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/ai/execute/` — validate and queue a one-time task.

The observer can use environment-scoped credentials for a transient authenticated inspection. The worker then repeats sign-in in its own isolated session. Existing browser cookies and profiles are not reused. See [AI execution documentation](../docs/ai-execution.md).


## Environment credential vault

Credentials are stored per **project environment** (for example, separate Staging and Production credentials). The API encrypts values with Fernet authenticated encryption; list responses expose only alias names and timestamps. The encryption key is supplied through `BROWSERPILOT_VAULT_KEY` and must be kept outside the database, repository, and frontend.

Generate a key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set the same key in the API and worker environments. Losing it makes stored credentials unrecoverable. Back it up securely and rotate through a planned re-encryption procedure, not by simply replacing the key.

Credential API (workspace owner/admin/developer):
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/environments/{environment_id}/secrets/` — list metadata only.
- `POST` to the same URL with JSON `{"name":"odoo_username","value":"..." }` — create or replace a credential.
- `DELETE /api/v1/workspaces/{workspace_id}/projects/{project_id}/environments/{environment_id}/secrets/{secret_id}/` — delete a credential.

Use lowercase aliases such as `odoo_username` and `odoo_password`. AI plans may refer to them as `{{secret:odoo_username}}` and `{{secret:odoo_password}}` in a `fill` step. The observer and worker decrypt values transiently in backend memory; the AI provider receives only aliases and sanitized page summaries. The worker fills them at runtime and masks credential fields with Chromium text-security styling in recorded video and screenshots. Secret placeholders—not plaintext—are stored in immutable test versions.

The worker must receive the same `BROWSERPILOT_VAULT_KEY` as the API. Configure the key before using the vault; do not use a development key in production. The Docker Compose setup reads the same root `.env` file for both processes.
