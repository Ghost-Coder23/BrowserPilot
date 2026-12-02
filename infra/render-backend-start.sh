#!/bin/sh
set -eu

cd /app/backend

# Apply schema changes before either long-running process starts.
python manage.py migrate --noinput
python manage.py collectstatic --noinput

# Keep one worker in the same service as the API so both processes use
# the same mounted evidence directory. The Blueprint runs one instance.
python manage.py run_browser_worker --poll-interval 3 &
worker_pid=$!

gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 2 \
  --threads 2 \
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
