# BrowserPilot Frontend

Next.js dashboard for BrowserPilot.

## Local development

1. Start Django from `backend/` (see the backend README).
2. Copy `.env.example` to `.env.local`. The default `DJANGO_API_URL=http://127.0.0.1:8000` is suitable when Django runs on the same computer.
3. Install and start the frontend:

```bash
npm install
npm run dev
```

Open http://localhost:3000. You do not need a public domain for local development.

## Authentication

The browser never receives Django JWT values. Next.js route handlers store access and refresh tokens in HttpOnly, SameSite=Lax cookies and proxy approved API paths to Django. HTTPS is required in production so cookies are Secure. The backend URL is server-only and must not use a `NEXT_PUBLIC_` variable.

Accounts are provisioned by an administrator through Django admin or `createsuperuser`. Self-service registration and password reset are not exposed.

## Connected features

- Login, session validation and logout with refresh-token revocation.
- Workspace listing, selection and creation.
- Workspace-scoped project listing and creation.
- Project editing and archiving.
- Default and additional project environments.
- Test Library connected to the versioned test authoring API.
- Queue execution against an immutable published version and view step results/artifact links.
- AI assistant with live page inspection, natural-language planning, one-time task queueing and WebM execution playback.
- Allowed-hostname display and server-side validation.

Other dashboard sections still contain illustrative prototype data. The Playwright worker must be started separately from Django; the backend runtime also needs Chromium for live page observation. See `../engine/README.md` and `../docs/ai-execution.md`.
