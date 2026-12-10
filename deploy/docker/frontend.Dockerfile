# syntax=docker/dockerfile:1.7
# ==============================================================================
# DocuFlow AI — Frontend Production Dockerfile (IMP-007)
# ==============================================================================
# Multi-stage build:
#   1. Builder: Node 24 + pnpm 12.21.0 (--frozen-lockfile), TypeScript + Vite build.
#   2. Runtime: Unprivileged Nginx static SPA server (port 8080, non-root uid 101),
#      local PDF.js worker (.mjs), runtime public config (/config.js), zero secrets.

FROM node:24-slim AS builder

ENV COREPACK_ENABLE_STRICT=0

RUN corepack enable && corepack prepare pnpm@12.21.0 --activate

WORKDIR /app/frontend

# Copy lockfile and workspace policy (including scoped minimumReleaseAgeExclude)
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./

RUN pnpm install --frozen-lockfile

# Copy frontend source files only (no .env, no backend, no secrets)
COPY frontend/index.html ./index.html
COPY frontend/vite.config.ts ./vite.config.ts
COPY frontend/tsconfig.json frontend/tsconfig.app.json frontend/tsconfig.node.json ./
COPY frontend/components.json ./components.json
COPY frontend/public ./public
COPY frontend/src ./src

# Public browser-accessible API base URL (never secrets or VITE_* credentials)
ARG API_PUBLIC_BASE_URL=http://127.0.0.1:8000
ENV API_PUBLIC_BASE_URL=${API_PUBLIC_BASE_URL}

RUN pnpm build


FROM nginxinc/nginx-unprivileged:stable-alpine AS runtime

USER root

RUN mkdir -p /tmp/docuflow-runtime \
    && chown -R 101:101 /tmp/docuflow-runtime

COPY deploy/docker/frontend-nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/frontend/dist /usr/share/nginx/html
COPY deploy/docker/frontend-entrypoint.sh /usr/local/bin/frontend-entrypoint.sh

RUN chmod 0755 /usr/local/bin/frontend-entrypoint.sh \
    && chown -R 101:101 /usr/share/nginx/html

USER 101

ENV API_PUBLIC_BASE_URL=http://127.0.0.1:8000

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/nginx-health"]

ENTRYPOINT ["/usr/local/bin/frontend-entrypoint.sh"]
