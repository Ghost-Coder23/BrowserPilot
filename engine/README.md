# BrowserPilot Playwright worker

The worker runs published test versions in a fresh, headless Chromium context. It is intentionally separate from Django request handling.

## Local prerequisites

- Python 3.11+
- Playwright Python package (installed through `backend/requirements.txt`)
- Chromium browser binary (`python -m playwright install chromium`)

## Run the worker

Start Django and the Next.js frontend as described in their READMEs. In a third terminal:

```powershell
cd backend
.venv\Scripts\Activate.ps1
python -m playwright install chromium
python manage.py run_browser_worker
```

The worker polls the database for queued runs. To process at most one queued run:

```powershell
python manage.py run_browser_worker --once
```

For local debugging with a visible Chromium window:

```powershell
python manage.py run_browser_worker --once --headed
```

## Security boundary

Every browser HTTP(S) request is checked against the project's exact hostname allowlist. The worker resolves DNS and rejects non-public IP addresses, including private, loopback, link-local, multicast and reserved addresses. Redirects and page subresources pass through the same request guard.

**This is defense in depth, not a complete network sandbox.** Chromium performs its own DNS resolution after the check, so DNS rebinding and time-of-check/time-of-use races cannot be eliminated by application code alone. Run the worker in a restricted container/VM with outbound network policy that blocks private, loopback, link-local, metadata-service and internal network ranges. Do not expose this worker to untrusted tenants on a general-purpose host yet. Local/private targets require a future explicitly enrolled local agent and separate approval policy.

Screenshots may contain application data. Store the local artifact directory securely and use test accounts and synthetic data. Artifact downloads require workspace authentication.

The worker is a single-process MVP. It records a heartbeat while a run is executing and marks a run interrupted only after its heartbeat lease expires (default: 180 seconds; configurable with `--stale-after`). This avoids treating a recently active run as abandoned during a worker restart. Distributed scheduling, live WebSocket updates, cancellation, automatic retries, and authenticated customer session reuse are not implemented yet. Browser video, visible pointer/click overlay and screenshots are recorded automatically for executions.
