import re
import threading
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections, transaction
from django.db.models import Q
from django.utils import timezone

from engine.executor import execute_test
from executions.models import ExecutionRun
from projects.models import ProjectSecret
from projects.vault import decrypt_secret


class Command(BaseCommand):
    help = "Execute queued BrowserPilot test runs using a local Playwright Chromium worker."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process at most one queued run and exit.")
        parser.add_argument("--poll-interval", type=float, default=3.0)
        parser.add_argument("--headed", action="store_true", help="Show the Chromium window (local debugging only).")
        parser.add_argument(
            "--stale-after",
            type=int,
            default=180,
            help="Mark a running execution interrupted only after this many seconds without a heartbeat.",
        )

    def handle(self, *args, **options):
        stale_after = max(30, options["stale_after"])
        self._fail_interrupted_runs(stale_after=stale_after)
        self.stdout.write(self.style.SUCCESS("BrowserPilot worker started."))
        while True:
            run_id = self._claim_next()
            if run_id:
                self._execute(
                    run_id,
                    headless=not options["headed"],
                    heartbeat_interval=max(5, min(30, stale_after / 3)),
                )
            elif options["once"]:
                self.stdout.write("No queued runs.")
                return
            else:
                time.sleep(max(0.5, options["poll_interval"]))

    def _fail_interrupted_runs(self, stale_after=180):
        """Recover only runs whose worker heartbeat has expired."""
        cutoff = timezone.now() - timedelta(seconds=max(30, stale_after))
        interrupted = ExecutionRun.objects.filter(
            status=ExecutionRun.Status.RUNNING,
        ).filter(
            stale_heartbeat_filter(cutoff)
        )
        count = interrupted.count()
        if count:
            interrupted.update(
                status=ExecutionRun.Status.FAILED,
                error_message=(
                    "Execution was interrupted because its worker heartbeat expired. "
                    "The workflow may have partially changed the target application. "
                    "Review the application before manually retrying this run."
                ),
                finished_at=timezone.now(),
            )
            self.stderr.write(
                self.style.WARNING(
                    f"Marked {count} stale execution run(s) as failed. Review target applications before retrying."
                )
            )
        return count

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
            now = timezone.now()
            run.status = ExecutionRun.Status.RUNNING
            run.started_at = now
            run.heartbeat_at = now
            run.save(update_fields=["status", "started_at", "heartbeat_at"])
            return run.id

    def _execute(self, run_id, headless=True, heartbeat_interval=15):
        run = ExecutionRun.objects.select_related("project", "test_version", "environment").get(pk=run_id)
        allowed_hosts = set(run.project.allowed_domains.values_list("hostname", flat=True))
        primary_host = (urlsplit(run.project.application_url).hostname or "").lower().rstrip(".")
        if primary_host:
            allowed_hosts.add(primary_host)
        environment = run.environment or run.project.environments.filter(is_default=True).first()
        start_url = environment.base_url if environment else run.project.application_url
        artifacts_dir = Path(settings.MEDIA_ROOT) / "browserpilot-runs" / str(run.id)
        secrets = {}
        heartbeat_stop = threading.Event()
        heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            args=(run_id, heartbeat_stop, heartbeat_interval),
            name=f"browserpilot-heartbeat-{run_id}",
            daemon=True,
        )
        heartbeat_thread.start()
        try:
            required_aliases = {
                match.group(1)
                for step in run.test_version.spec.get("steps", [])
                if step.get("action") == "fill" and isinstance(step.get("value"), str)
                for match in [re.fullmatch(r"\{\{secret:([a-z][a-z0-9_]{1,63})\}\}", step["value"])]
                if match
            }
            if environment and required_aliases:
                secrets = {
                    item.name: decrypt_secret(item.encrypted_value)
                    for item in ProjectSecret.objects.filter(environment=environment, name__in=required_aliases)
                }
            result = execute_test(
                spec=run.test_version.spec,
                allowed_hosts=allowed_hosts,
                artifacts_dir=artifacts_dir,
                start_url=start_url,
                secrets=secrets,
                headless=headless,
            )
            run.result = result
            run.status = ExecutionRun.Status.PASSED if result["status"] == "passed" else ExecutionRun.Status.FAILED
            if run.status == ExecutionRun.Status.FAILED:
                failed = next((step for step in result["steps"] if step["status"] == "failed"), {})
                run.error_message = failed.get("error", "Browser execution failed.")
        except Exception as exc:
            run.status = ExecutionRun.Status.FAILED
            run.error_message = "Browser execution failed. Check worker logs for a redacted diagnostic."
            run.result = {"status": "failed", "steps": [], "artifact_names": []}
            self.stderr.write(f"{run.id}: execution failed ({type(exc).__name__}); details redacted.")
        finally:
            secrets.clear()
            heartbeat_stop.set()
            heartbeat_thread.join(timeout=max(2, heartbeat_interval))
        run.finished_at = timezone.now()
        run.save(update_fields=["result", "status", "error_message", "finished_at", "heartbeat_at"])
        self.stdout.write(f"{run.id}: {run.status}")

    def _heartbeat_loop(self, run_id, stop_event, interval):
        """Keep a live lease while Playwright is executing outside the request process."""
        while not stop_event.wait(interval):
            close_old_connections()
            try:
                ExecutionRun.objects.filter(
                    pk=run_id,
                    status=ExecutionRun.Status.RUNNING,
                ).update(heartbeat_at=timezone.now())
            except Exception as exc:
                self.stderr.write(
                    f"{run_id}: heartbeat update failed ({type(exc).__name__}); details redacted."
                )
            finally:
                close_old_connections()


def stale_heartbeat_filter(cutoff):
    # Legacy running rows without a heartbeat fall back to their start timestamp.
    return Q(heartbeat_at__lt=cutoff) | Q(heartbeat_at__isnull=True, started_at__lt=cutoff)
