#!/bin/sh
set -eu

cd /app/backend

# Apply schema changes before either long-running process starts.
python manage.py migrate --noinput
python manage.py collectstatic --noinput

# Optional one-time administrator bootstrap for Render Free, where Shell access
# is unavailable. The account is created only when it does not already exist.
if [ -n "${BROWSERPILOT_BOOTSTRAP_ADMIN_PASSWORD:-}" ]; then
  python - <<'PY'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ.get("BROWSERPILOT_BOOTSTRAP_ADMIN_USERNAME", "admin").strip()
email = os.environ.get("BROWSERPILOT_BOOTSTRAP_ADMIN_EMAIL", "").strip()
password = os.environ["BROWSERPILOT_BOOTSTRAP_ADMIN_PASSWORD"]
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print("Created initial BrowserPilot administrator.")
else:
    print("BrowserPilot administrator already exists; credentials were not changed.")
PY
fi

# Keep one sequential worker beside the API. Render Free has only 512 MB RAM,
# so use one Gunicorn worker and one thread to reduce baseline memory usage.
python manage.py run_browser_worker --poll-interval 3 &
worker_pid=$!

gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 1 \
  --threads 1 \
  --timeout 120 &
web_pid=$!

stop_processes() {
  kill "$worker_pid" "$web_pid" 2>/dev/null || true
  wait "$worker_pid" 2>/dev/null || true
  wait "$web_pid" 2>/dev/null || true
}

trap stop_processes INT TERM

# If either process exits, stop the other and let Render restart the service.
while kill -0 "$worker_pid" 2>/dev/null && kill -0 "$web_pid" 2>/dev/null; do
  sleep 2
done

stop_processes
exit 1
