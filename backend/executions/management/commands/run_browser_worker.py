import time
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from executions.models import ExecutionRun
from projects.models import AllowedDomain, ProjectEnvironment
from browserpilot_engine.executor import execute_test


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
        for environment in ProjectEnvironment.objects.filter(project=run.project):
            from urllib.parse import urlsplit
            host = (urlsplit(environment.base_url).hostname or "").lower().rstrip(".")
            if host:
                allowed_hosts.add(host)
        artifacts_dir = Path(settings.MEDIA_ROOT) / "browserpilot-runs" / str(run.id)
        try:
            result = execute_test(
                spec=run.test_version.spec,
                allowed_hosts=allowed_hosts,
                artifacts_dir=artifacts_dir,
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
