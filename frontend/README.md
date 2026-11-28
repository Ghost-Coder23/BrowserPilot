# BrowserPilot Frontend

Next.js dashboard for BrowserPilot.

## Local development

1. Start the Django API from `backend/` (see the backend README).
2. Copy `.env.example` to `.env.local` and set `DJANGO_API_URL` to an address reachable by the Next.js server.
3. Install and start the frontend:

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Authentication

The browser never receives Django JWT values. The Next.js route handlers store access and refresh tokens in HttpOnly, SameSite=Lax cookies and proxy approved API paths to Django. Set HTTPS in production so cookies are Secure. The backend URL is server-only and must not use a `NEXT_PUBLIC_` variable.

Accounts are currently provisioned by an administrator through Django admin. Self-service registration and password reset are not exposed.

## Connected features

- Login and logout.
- Refresh-token rotation and refresh-token revocation.
- Workspace listing and creation.
- Workspace-scoped project listing and creation.
- Project environment and allowed-host display.

Other dashboard sections still contain illustrative prototype data. Browser execution is not implemented.
