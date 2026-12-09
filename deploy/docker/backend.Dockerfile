# syntax=docker/dockerfile:1.7
# ==============================================================================
# DocuFlow AI — Backend Production Dockerfile (IMP-007)
# ==============================================================================
# Stack: Python 3.13 (Debian Bookworm, glibc >= 2.28 for pymupdf manylinux_2_28),
#        uv locked dependencies (--no-dev), SQLite + Alembic, single-process Uvicorn (D08).
# Notices: Includes THIRD_PARTY_NOTICES.md and backend/licenses/ per ADR D10.

FROM ghcr.io/astral-sh/uv:0.13.7 AS uv_bin

FROM python:3.13-slim-bookworm AS builder

COPY --from=uv_bin /uv /uvx /usr/local/bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app/backend

COPY backend/pyproject.toml backend/uv.lock ./

RUN uv sync --locked --no-dev --no-install-project


FROM python:3.13-slim-bookworm AS runtime

# Install IANA timezone database required by ZoneInfo("America/Lima") (ADR D06)
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# Dedicated non-root runtime user
RUN groupadd --gid 10001 docuflow \
    && useradd --uid 10001 --gid 10001 --shell /usr/sbin/nologin --create-home docuflow

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=local \
    APP_DEBUG=false \
    APP_TIMEZONE=America/Lima \
    DATABASE_PATH=/data/db/docuflow.db \
    DOCUMENT_STORAGE_PATH=/data/documents

WORKDIR /app/backend

# Copy locked virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Copy application code and Alembic migrations (excluding tests and dev configs)
COPY backend/alembic.ini ./alembic.ini
COPY backend/app ./app
COPY backend/migrations ./migrations

# Copy mandatory third-party notices and PyMuPDF GNU AGPL v3 texts (ADR D10)
COPY THIRD_PARTY_NOTICES.md /app/THIRD_PARTY_NOTICES.md
COPY backend/licenses /app/backend/licenses

# Copy controlled startup entrypoint (runs Alembic upgrade head before Uvicorn)
COPY deploy/docker/backend-entrypoint.sh /usr/local/bin/backend-entrypoint.sh
RUN chmod 0755 /usr/local/bin/backend-entrypoint.sh \
    && mkdir -p /data/db /data/documents \
    && chown -R docuflow:docuflow /app /data

USER docuflow

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; resp = urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3); sys.exit(0 if resp.status == 200 else 1)"]

ENTRYPOINT ["/usr/local/bin/backend-entrypoint.sh"]
