#!/bin/sh
# Writes the runtime configuration the Angular app loads before it starts, so one image works
# on localhost (API on another port, i.e. cross-origin + CORS) and on a server (same origin via /api).
set -eu
api="${API_BASE_URL:-}"
case "$api" in
  *\"*|*\\*|*[[:space:]]*) echo "API_BASE_URL must not contain quotes, backslashes or spaces" >&2; exit 1 ;;
esac
api="${api%/}"
printf '{"apiBaseUrl":"%s"}\n' "$api" > /usr/share/nginx/html/assets/config.json
echo "runtime config: apiBaseUrl='${api}'"
