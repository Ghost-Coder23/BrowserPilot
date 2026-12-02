# Deploy BrowserPilot to Render

This Blueprint deploys the Next.js frontend, Django API, PostgreSQL, and a single Playwright worker.

## Why the API and worker share one service

BrowserPilot currently writes screenshots and recordings to local media storage. Render persistent disks are attached to one service instance and cannot be mounted by a separate API and worker service. The Render start script therefore runs the API and one sequential worker in the same backend service, sharing the same mounted media directory.

This is an initial single-instance pilot topology, not a horizontally scalable production setup.

## Deploy

1. Sign in to [Render](https://dashboard.render.com/).
2. Open [New Blueprint](https://dashboard.render.com/blueprints).
3. Connect the GitHub account that owns `Ghost-Coder23/BrowserPilot`, if it is not connected already.
4. Select the `BrowserPilot` repository and the `main` branch.
5. Render detects the root `render.yaml`. Review the three resources and their plans before applying.
6. Apply the Blueprint and wait for the database, API and frontend deploys to finish.
7. Open the `browserpilot-frontend` service URL. The first frontend request may take longer if its free instance has spun down.

Render generates the Django secret and Fernet vault key during Blueprint creation. Keep the vault key safe: losing it makes saved encrypted credentials unrecoverable. Do not commit either value or paste them into chat.

## Cost and plan notes

The Blueprint intentionally uses:
- Frontend: Free web service (512 MB; sleeps after 15 minutes without inbound traffic).
- API + Playwright worker: `1c-2g` paid service, needed for a browser workload and a persistent media disk.
- Evidence disk: 2 GB persistent disk attached to the API/worker service.
- PostgreSQL: `0.1c-256mb` paid database so the database does not expire after 30 days.

Render's published prices at the time this configuration was prepared are approximately $25/month for the API service, $0.50/month for a 2 GB disk, and $6/month for PostgreSQL. The frontend is on the free plan. Confirm current prices in Render before applying; billing is controlled by Render and this repository cannot create or authorize your Render account's resources.

## Finish first-run setup

After both services are healthy:

1. Open the Render dashboard and select the `browserpilot-api` service.
2. Open its Shell and run:

   ```bash
   python manage.py createsuperuser
   ```

3. Set an `OPENROUTER_API_KEY` environment variable on `browserpilot-api` if you want AI planning enabled. Redeploy the service after saving it.
4. Open the frontend URL and sign in with the superuser credentials.
5. Create a workspace, project and a development/staging environment. Add only a test application whose hostname you control.

## Important limitations

- This is a first deployment configuration, not proof that the application has passed a live Render deployment or end-to-end acceptance test.
- The free frontend can sleep and take about a minute to wake.
- There is one worker and one backend instance. Do not scale the backend horizontally while it has a local persistent disk.
- BrowserPilot's application-level URL and DNS checks are not a complete network sandbox. Host-level egress controls are still required before accepting untrusted users or arbitrary target URLs.
- Use synthetic data and staging credentials only. Do not connect production ERP systems or store production credentials during this pilot.
- Back up PostgreSQL, the media disk and the Fernet key separately. The Fernet key is required to decrypt saved credentials.
