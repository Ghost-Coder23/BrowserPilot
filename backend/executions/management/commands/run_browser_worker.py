import time
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from urllib.parse import urlsplit

from executions.models import ExecutionRun
from engine.executor import execute_test\nfrom projects.models import ProjectEnvironment, ProjectSecret\nfrom projects.vault import decrypt_secret


class Command(BaseCommand):
    help = "Execute queued BrowserPilot test runs using a local Playwright Chromium worker."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process at most one queued run and exit.")
        parser.add_argument("--poll-interval", type=float, default=3.0)
        parser.add_argument("--headed", action="store_true", help="Show the Chromium window (local debugging only).")

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("BrowserPilot worker started."))
        while True:
            run_id = self._claim_next()
            if run_id:
                self._execute(run_id, headless=not options["headed"])
            elif options["once"]:
                self.stdout.write("No queued runs.")
                return
            else:
                time.sleep(max(0.5, options["poll_interval"]))

    def _claim_next(self):
        with transaction.atomic():
            run = (
                ExecutionRun.objects.select_for_update()
                .filter(status=ExecutionRun.Status.QUEUED)
                .order_by("created_at")
                .first()
            )
            if not run:
                return None
            run.status = ExecutionRun.Status.RUNNING
            run.started_at = timezone.now()
            run.save(update_fields=["status", "started_at"])
            return run.id

    def _execute(self, run_id, headless=True):
        run = ExecutionRun.objects.select_related("project", "test_version").get(pk=run_id)
        allowed_hosts = set(run.project.allowed_domains.values_list("hostname", flat=True))
        primary_host = (urlsplit(run.project.application_url).hostname or "").lower().rstrip(".")
        if primary_host:
            allowed_hosts.add(primary_host)
        environment = run.environment or run.project.environments.filter(is_default=True).first()\n        secrets = {}\n        if environment:\n            secrets = {item.name: decrypt_secret(item.encrypted_value) for item in ProjectSecret.objects.filter(environment=environment)}\n        start_url = environment.base_url if environment else run.project.application_url\n        artifacts_dir = Path(settings.MEDIA_ROOT) / "browserpilot-runs" / str(run.id)
        try:
            result = execute_test(
                spec=run.test_version.spec,
                allowed_hosts=allowed_hosts,
                artifacts_dir=artifacts_dir,
                start_url=run.project.application_url,
                headless=headless,
            )
            run.result = result
            run.status = ExecutionRun.Status.PASSED if result["status"] == "passed" else ExecutionRun.Status.FAILED
            if run.status == ExecutionRun.Status.FAILED:
                failed = next((step for step in result["steps"] if step["status"] == "failed"), {})
                run.error_message = failed.get("error", "Browser execution failed.")
        except Exception as exc:
            run.status = ExecutionRun.Status.FAILED
            run.error_message = str(exc)[:2000]
            run.result = {"status": "failed", "steps": [], "artifact_names": []}
        run.finished_at = timezone.now()
        run.save(update_fields=["result", "status", "error_message", "finished_at"])
        self.stdout.write(f"{run.id}: {run.status}")
