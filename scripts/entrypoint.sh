#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/app"
cd "$ROOT_DIR"

echo "Starting entrypoint: waiting for database..."

# wait for Postgres
until pg_isready -h "${POSTGRES_SERVER:-db}" -p "${POSTGRES_PORT:-5432}" -U "${POSTGRES_USER:-postgres}" >/dev/null 2>&1; do
  echo "Waiting for postgres..."
  sleep 1
done

echo "Database is ready. Running migrations (if alembic available)..."
if [ -d "$ROOT_DIR/alembic" ]; then
  alembic upgrade head || true
else
  echo "No alembic directory found; skipping migrations."
fi

NUM_WORKERS=${WEB_CONCURRENCY:-1}
HOST=0.0.0.0
PORT=${PORT:-8080}

echo "Starting uvicorn on ${HOST}:${PORT} with ${NUM_WORKERS} worker(s)"
exec uvicorn app.main:app --host ${HOST} --port ${PORT} --workers ${NUM_WORKERS}
