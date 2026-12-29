#!/bin/sh
set -e

SERVICE_ROLE="${SERVICE_ROLE:-web}"

echo "[entrypoint] Role: ${SERVICE_ROLE}"

# Wait for PostgreSQL
python - <<'PY'
import os, socket, time, urllib.parse

db_url = os.environ.get("DATABASE_URL")
if db_url:
    parsed = urllib.parse.urlparse(db_url)
    host = parsed.hostname or os.environ.get("POSTGRES_HOST", "db")
    port = parsed.port or int(os.environ.get("POSTGRES_PORT", "5432"))
else:
    host = os.environ.get("POSTGRES_HOST", "db")
    port = int(os.environ.get("POSTGRES_PORT", "5432"))

for attempt in range(1, 31):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"[entrypoint] PostgreSQL reachable at {host}:{port}")
            break
    except OSError:
        print(f"[entrypoint] Waiting for PostgreSQL ({attempt}/30)...")
        time.sleep(2)
else:
    raise SystemExit("PostgreSQL did not become reachable in time.")
PY

# Wait for Redis
python - <<'PY'
import os, socket, time, urllib.parse

redis_url = os.environ.get("REDIS_URL", "redis://redis:6379/0")
parsed = urllib.parse.urlparse(redis_url)
host = parsed.hostname or "redis"
port = parsed.port or 6379

for attempt in range(1, 31):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"[entrypoint] Redis reachable at {host}:{port}")
            break
    except OSError:
        print(f"[entrypoint] Waiting for Redis ({attempt}/30)...")
        time.sleep(2)
else:
    raise SystemExit("Redis did not become reachable in time.")
PY

if [ "$SERVICE_ROLE" = "web" ]; then
    echo "[entrypoint] Running database migrations..."
    python manage.py migrate --noinput

    echo "[entrypoint] Initializing object storage bucket..."
    python manage.py init_storage || echo "[entrypoint] Warning: storage init skipped/retrying later."

    if [ "${SEED_DEMO_DATA:-true}" = "true" ]; then
        echo "[entrypoint] Seeding demo catalog (idempotent)..."
        python manage.py seed_demo || echo "[entrypoint] Warning: seed_demo encountered an error."
    fi

    echo "[entrypoint] Collecting static files..."
    python manage.py collectstatic --noinput

    echo "[entrypoint] Starting Gunicorn..."
    exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers "${GUNICORN_WORKERS:-3}" \
        --timeout 60 \
        --access-logfile - \
        --error-logfile -

elif [ "$SERVICE_ROLE" = "celery_worker" ]; then
    echo "[entrypoint] Starting Celery worker..."
    exec celery -A config worker --loglevel=info --concurrency="${CELERY_CONCURRENCY:-2}"

elif [ "$SERVICE_ROLE" = "celery_beat" ]; then
    echo "[entrypoint] Starting Celery beat..."
    exec celery -A config beat --loglevel=info --schedule=/tmp/celerybeat-schedule

else
    exec "$@"
fi
