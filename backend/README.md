# BrowserPilot API

Django REST Framework control-plane API. This first backend slice provides JWT authentication, workspace membership, project CRUD, and project environments.

## Local setup

Requires Python 3.11+. PostgreSQL 15+ is recommended; SQLite is used automatically when DATABASE_URL is absent.

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Set a long random DJANGO_SECRET_KEY and DJANGO_DEBUG=false outside local development. Never commit .env.

## Authentication

POST /api/v1/auth/token/ with username and password to obtain a short-lived JWT. Send Authorization: Bearer <access> on API requests. Refresh at /api/v1/auth/token/refresh/. Access tokens last 15 minutes; refresh tokens last 7 days and rotate.

The frontend must not store tokens in localStorage. Before production browser auth, move token handling to secure HttpOnly cookies behind a same-site deployment/BFF.

## API

- GET /health/ — API and database health
- POST /api/v1/workspaces/ — create a workspace; creator becomes owner
- GET /api/v1/workspaces/ — only workspaces the caller belongs to
- GET|POST /api/v1/workspaces/{workspace_id}/projects/
- GET|PATCH|DELETE /api/v1/workspaces/{workspace_id}/projects/{project_id}/
- GET|POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/environments/

Project reads require workspace membership. Create/update requires owner, admin, or developer. Delete requires owner or admin. Queries are scoped through the authenticated user's memberships.

## Browser target safety boundary

The API rejects obvious localhost/private IP targets and stores an explicit hostname allowlist. This is only a syntactic guard, not a complete SSRF boundary. The execution worker must resolve DNS, reject non-public resolved addresses, revalidate redirects and subresource requests, defend against DNS rebinding, and enforce network egress restrictions. Do not run automation against arbitrary URLs until worker-side enforcement exists.

## Tests

```bash
python manage.py test workspaces projects
python manage.py check
```

No browser execution, AI orchestration, Celery jobs, invitations, billing, or frontend API integration yet. Workspace creation is authenticated-user-only; user registration and invitations are not exposed.
