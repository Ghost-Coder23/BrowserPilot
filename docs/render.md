# Deploy BrowserPilot to Render (Free trial)

This Blueprint deploys the Next.js frontend, Django API, PostgreSQL, and a single Playwright worker using Render's free resources.

## Free-tier topology

The API and one sequential Playwright worker share one web service. This keeps the initial setup simple and avoids a separate paid worker. The frontend calls the API through its public HTTPS URL because Render Free web services can send private-network requests but cannot receive them.

## Deploy

1. Sign in to [Render](https://dashboard.render.com/).
2. Create a Blueprint from the `Ghost-Coder23/BrowserPilot` GitHub repository and select `main`.
3. Render reads the root `render.yaml`. Confirm that both web services and PostgreSQL show the **Free** plan.
4. Apply the Blueprint.
5. Wait for the API, database, and frontend deploys to finish.
6. Open the `browserpilot-frontend` service URL.

The Blueprint generates the Django secret and vault encryption key. Keep the vault key safe: losing it makes saved encrypted credentials unrecoverable. Do not commit either generated value or paste them into chat.

## Free-tier limitations (important)

- Free web services have 512 MB RAM, can be restarted by Render, and spin down after 15 minutes without inbound traffic. Waking up can take about a minute.
- Free web services have ephemeral filesystems. Screenshots, videos, recordings and other local evidence can disappear after a restart, spin-down or redeploy. Do not treat them as durable artifacts.
- The free PostgreSQL database expires 30 days after creation. Export data before expiry and recreate/migrate the database if you continue using the trial.
- Free web services cannot receive private-network traffic. The frontend therefore uses the API's public HTTPS URL. This requires the API service to retain the expected Render subdomain `browserpilot-api.onrender.com`; if Render assigns a different URL, update `DJANGO_API_URL` on the frontend to match.
- Chromium/Playwright is memory-intensive. The 512 MB API service may be terminated during browser launches or heavier tests. A successful deployment does not guarantee browser execution will work reliably on Free.
- Free web services do not provide dashboard shell/SSH access, so create the first admin user using a temporary one-off mechanism or add a secure setup command before deployment. Do not assume you can use the paid-service Shell instructions on a Free instance.
- Render free resources are intended for testing and hobby projects, not production.

## First-run administrator

Render Free does not provide Dashboard Shell access. For this reason, the backend start script supports a one-time administrator bootstrap using these API-service environment variables:

- `BROWSERPILOT_BOOTSTRAP_ADMIN_USERNAME` (defaults to `admin`)
- `BROWSERPILOT_BOOTSTRAP_ADMIN_EMAIL` (optional)
- `BROWSERPILOT_BOOTSTRAP_ADMIN_PASSWORD` (required to create the account)

Set them in the Render Dashboard or through the Render API, then redeploy the API. The script creates the administrator only if that username does not already exist; it never resets an existing account's password. After the first successful bootstrap, clear all three variables from the service environment. Do not expose an unauthenticated public registration or setup endpoint.

Set `OPENROUTER_API_KEY` on the API service if AI planning is needed. Keep it private.

Use synthetic data and staging credentials only. Do not connect production ERP systems or store production credentials during this trial.

## Security and scale notes

- This is a first deployment configuration, not proof that the application has passed a live Render deployment or end-to-end acceptance test.
- BrowserPilot's application-level URL and DNS checks are not a complete network sandbox. Host-level egress controls are still required before accepting untrusted users or arbitrary target URLs.
- The single API/worker service is not horizontally scalable in this configuration.
