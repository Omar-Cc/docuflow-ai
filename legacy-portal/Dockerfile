# ==============================================================================
# DocuFlow AI — Independent Simulated Legacy Portal (IMP-021)
# ==============================================================================
# Minimal Python 3.12 Alpine image:
# - Zero third-party runtime dependencies (stdlib ThreadingHTTPServer + sqlite3)
# - Includes `wget` natively for deploy/docker/compose.legacy-portal.example.yaml healthcheck
# - Runs strictly as unprivileged non-root user with persistent /data volume
# ==============================================================================

FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LEGACY_HOST=0.0.0.0 \
    LEGACY_PORT=8081 \
    LEGACY_DB_PATH=/data/legacy_portal.db \
    APP_TIMEZONE=America/Lima

RUN addgroup -S -g 1000 legacy \
    && adduser -S -u 1000 -G legacy legacy \
    && mkdir -p /app /data \
    && chown -R legacy:legacy /app /data

WORKDIR /app
COPY --chown=legacy:legacy app/ /app/app/

USER legacy

EXPOSE 8081

CMD ["python", "-m", "app.server"]
