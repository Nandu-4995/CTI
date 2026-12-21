#!/bin/sh
# Container entrypoint: wait for DB -> migrate -> seed (via app lifespan) -> serve.
set -e

echo "[start] waiting for database..."
python scripts/wait_for_db.py

echo "[start] applying migrations (alembic upgrade head)..."
alembic upgrade head

echo "[start] launching API server..."
if [ "${UVICORN_RELOAD:-false}" = "true" ]; then
  exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
else
  exec uvicorn app.main:app --host 0.0.0.0 --port 8000
fi
