#!/bin/sh
set -eu

RAW_URL="${API_PUBLIC_BASE_URL:-http://127.0.0.1:8000}"

# Validate public-only URL format (http/https, no embedded credentials, no quotes/control chars)
case "$RAW_URL" in
    http://*|https://*)
        ;;
    *)
        echo "[docuflow-frontend] ERROR: API_PUBLIC_BASE_URL must start with http:// or https://" >&2
        exit 1
        ;;
esac

case "$RAW_URL" in
    *@*|*\"*|*\'*|*\<*|*\>*|*\`*|*\$*|*\\*)
        echo "[docuflow-frontend] ERROR: API_PUBLIC_BASE_URL contains forbidden characters or credentials." >&2
        exit 1
        ;;
esac

# Strip trailing slash
CLEAN_URL="$(printf '%s' "$RAW_URL" | sed 's:/*$::')"

mkdir -p /tmp/docuflow-runtime
cat > /tmp/docuflow-runtime/config.js <<EOF
window.__DOCUFLOW_CONFIG__ = {
  apiPublicBaseUrl: "${CLEAN_URL}"
};
EOF

echo "[docuflow-frontend] Public runtime config written (API_PUBLIC_BASE_URL=${CLEAN_URL})."
exec nginx -g "daemon off;"
