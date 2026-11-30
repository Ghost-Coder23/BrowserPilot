# Live browser observation and AI execution

## Current workflow

1. Observe the selected project environment URL in an isolated Chromium session.
2. If a recognizable login form and saved environment credentials are available, the observer attempts sign-in transiently and summarizes the resulting page.
3. Send the instruction, sanitized page summaries and credential alias names to the AI planner. Credential values are never sent to the model.
4. Validate the generated plan against Test Spec v1, trusted-action policy and the project's approved host list.
5. Queue a one-time task or save a reusable test draft.
6. Execute queued work in a fresh Playwright session. The worker repeats login using encrypted environment credentials and executes the validated actions.
7. Preserve WebM video, visible pointer/click overlay, screenshots, step timing and outcomes as run evidence.

## Observation and credential safety

The observer uses fixed read-only DOM inspection. It does not collect form values, passwords, hidden fields, cookies or browser storage. Email-like strings, bearer tokens and long secret-like values are redacted before page summaries are sent to the configured AI provider.

Credentials are stored per project environment using Fernet authenticated encryption. The API returns alias metadata only. The API observer and worker decrypt values transiently in process memory; the AI provider receives alias names and sanitized page summaries only. The execution spec stores placeholders such as `{{secret:odoo_password}}`, never the plaintext value.

The executor applies Chromium text-security styling to fields filled from secret placeholders. This obscures the input characters in normal video/screenshot rendering, but it is not a guarantee that an application will never display a submitted username elsewhere. Use synthetic test accounts and review evidence before sharing it.

## Trusted policy

Routine actions can run unattended under the selected trusted policy when the plan is valid and the environment is active. Confirm/approve/validate/post/submit actions must be explicitly requested and are restricted to development/staging. Payment, deletion, cancellation, external messaging and other high-impact actions remain blocked until explicit workspace authorization grants exist. Sensitive actions are not run unattended in production.

## Runtime and deployment

The API and worker both require the Playwright Python package and Chromium. The worker is a separate process. A single-VPS Docker Compose deployment is documented in [deployment.md](deployment.md).

The current Compose setup runs one sequential worker and stores evidence in a shared Docker volume. It is suitable as a small internal pilot baseline, not as a complete multi-tenant hostile-target sandbox. Application-level DNS checks alone cannot eliminate DNS rebinding or replace host-level egress restrictions. Before accepting arbitrary target URLs, block loopback, private, link-local, metadata-service and internal service networks at the host/container network boundary.


### Target URL validation coverage

The worker validates each HTTP(S) request against the exact project hostname allowlist, normalizes case/trailing dots and internationalized hostnames, rejects embedded URL credentials and local hostnames, and rejects a hostname if any DNS answer is not globally routable. The checks are exercised by `engine.test_security` in backend CI.

These checks are not a network sandbox. DNS can change between validation and Chromium's connection, and container bridge networks do not automatically enforce destination-IP policy. Before exposing the worker to untrusted users or arbitrary URLs, deploy it behind a host/container egress policy that blocks loopback, RFC1918/private, link-local, multicast, reserved, IPv4-mapped IPv6, cloud metadata, and internal service ranges for both IPv4 and IPv6. Verify the policy from inside the actual worker container, including redirects and subresource requests. Do not treat the Compose `egress` bridge as that policy.

## Current limitations

- Login automation supports recognizable username/password forms only. MFA, CAPTCHA, SSO, persistent browser profiles and session enrollment are not supported.
- Local/private applications require the future customer-side local agent.
- Live browser streaming/WebSockets, cancellation, distributed workers, automatic retry scheduling and richer AI task history remain future work. The single worker now records heartbeats and recovers stale runs, but does not yet support multi-worker lease ownership.
- Some dashboard sections still use illustrative prototype data.
- No real Odoo end-to-end workflow or clean VPS deployment has been verified yet.
