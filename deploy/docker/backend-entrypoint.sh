#!/bin/sh
set -eu

DB_PATH="${DATABASE_PATH:-/data/db/docuflow.db}"
STORAGE_PATH="${DOCUMENT_STORAGE_PATH:-/data/documents}"

DB_DIR="$(dirname "$DB_PATH")"
mkdir -p "$DB_DIR" "$STORAGE_PATH"

echo "[docuflow-backend] Applying Alembic migrations (upgrade head)..."
alembic upgrade head

echo "[docuflow-backend] Starting Uvicorn single-process ASGI server (D08) on 0.0.0.0:8000..."
exec uvicorn app.main:get_asgi_app --factory --host 0.0.0.0 --port 8000 --workers 1
