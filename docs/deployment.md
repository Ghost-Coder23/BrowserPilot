# BrowserPilot deployment (single VPS)

This is a **single-server MVP deployment**, not a horizontally scaled SaaS installation. It runs PostgreSQL, the Django API, one sequential Playwright worker and the Next.js frontend. Redis/Celery and WebSockets are not runtime dependencies yet.

## Server expectations

- Ubuntu 22.04/24.04 or another Docker-supported Linux host
- Docker Engine and the Docker Compose plugin
- 4 CPU cores and 8 GB RAM recommended for a small internal pilot
- A domain with HTTPS for normal use
- At least 30 GB free disk space; browser videos and screenshots accumulate in the media volume

The browser worker is intentionally a single process. Start with one browser task at a time on a small VPS. Do not expose the Django API, PostgreSQL or worker ports publicly.

## Configure secrets

From the repository root on the server:

```bash
cp .env.production.example .env
```

Edit `.env` and set:
- A unique long random `POSTGRES_PASSWORD` (use letters and numbers to avoid URL-encoding problems in the database URL)
- A unique `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS` to include the real BrowserPilot domain
- A generated Fernet `BROWSERPILOT_VAULT_KEY`
- `OPENROUTER_API_KEY` only if AI planning should be enabled

Generate Django and vault keys without putting them in Git:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
docker compose --env-file .env -f infra/docker-compose.yml build api
docker compose --env-file .env -f infra/docker-compose.yml run --rm api python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

The first command generates a high-entropy alphanumeric password suitable for the Compose database URL. The Django secret can use the same command output. The final command builds the backend image if needed and prints a Fernet key; copy it into `.env` without committing it. Keep a secure offline backup of the vault key. Losing it makes saved credentials unrecoverable. Never paste secrets into source files, GitHub commits or chat.

## Build and start

```bash
docker compose --env-file .env -f infra/docker-compose.yml config
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
docker compose --env-file .env -f infra/docker-compose.yml ps
```

The frontend listens on `127.0.0.1:3000` for a host-based reverse proxy. Configure Nginx to forward the BrowserPilot domain to that address, enable HTTPS, and forward the original `Host` and `X-Forwarded-Proto: https` headers.

If your Nginx reverse proxy also runs in Docker, connect only that Nginx container to the dedicated frontend proxy network and use the Compose service name as the upstream:

```bash
docker network connect browserpilot_proxy <your-nginx-container-name>
```

Then configure its upstream as `http://frontend:3000`. The `browserpilot_proxy` network is isolated and contains only the frontend; the API, worker and database are not attached to it. Do not proxy public traffic directly to the API or database.

The API and worker also join a dedicated outbound network so the API can contact the configured AI provider and the worker can reach hosted test applications. PostgreSQL remains on an internal-only data network. This Docker network split is not a complete outbound security boundary: before accepting untrusted workspaces or arbitrary target URLs, enforce host-level egress firewall rules that block private, loopback, link-local, cloud metadata and internal service ranges.

For an initial test before buying/configuring a domain, keep port 3000 bound to loopback and open an SSH tunnel from your Windows PC:

```powershell
ssh -L 3000:127.0.0.1:3000 <server-user>@<server-ip>
```

Keep that terminal open and browse to `http://localhost:3000`. Do not open port 3000 to the public internet. Use a real HTTPS domain before inviting other users or storing real credentials.

After the API reports healthy, create the initial owner account:

```bash
docker compose --env-file .env -f infra/docker-compose.yml exec api python manage.py createsuperuser
```

Then sign in through the BrowserPilot web interface and create a workspace and project. The Django admin is not required for normal workspace operations.

## Operations

```bash
# Follow application and worker logs
docker compose --env-file .env -f infra/docker-compose.yml logs -f api worker frontend

# Restart after changing .env
docker compose --env-file .env -f infra/docker-compose.yml up -d

# Update to a newer reviewed develop/release commit
git pull
docker compose --env-file .env -f infra/docker-compose.yml up -d --build

# Stop without deleting data
docker compose --env-file .env -f infra/docker-compose.yml down
```

PostgreSQL, browser evidence and static assets are stored in named Docker volumes. `down -v` deletes those volumes and must not be used as a routine update command. Back up PostgreSQL and the media volume, and keep the vault key backup separate.

## Pilot safety boundary

- Use a dedicated Odoo staging database and a test account with minimum permissions.
- Use synthetic supplier/product data. Confirming a purchase order is a business action; only test it when the staging database is isolated and the action is explicitly requested.
- Do not add production credentials or production projects to an unattended trusted workflow.
- The current application-level URL/DNS checks are not a complete network sandbox. Before allowing untrusted users to submit arbitrary target URLs, enforce host-level outbound firewall rules for browser workers that block loopback, private, link-local, cloud metadata and internal service networks.
- A user-controlled local/private application requires the future local-agent component; this deployment cannot reach a user's laptop or private LAN safely.
- Keep the VPS firewall closed except for SSH and HTTPS (and HTTP only for certificate issuance/redirects).

## Current MVP limitations

The dashboard includes prototype/demo data in some areas. One-time tasks currently reuse immutable TestCase/TestVersion records. The worker polls the database and runs one task at a time; the worker now records periodic heartbeats and recovers runs only after their heartbeat expires; distributed scheduling, cancellation, live WebSocket streaming, retry scheduling, a local agent, MFA/SSO support and self-service registration/password reset are not available yet. These are follow-up milestones, not features to assume are production-ready.
