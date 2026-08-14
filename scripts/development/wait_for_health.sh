#!/usr/bin/env bash
# Polls the local API /health endpoint until it responds or times out.
set -euo pipefail

PORT="${API_PORT:-8000}"
URL="http://localhost:${PORT}/health"
ATTEMPTS="${1:-30}"

for attempt in $(seq 1 "$ATTEMPTS"); do
  if curl --fail --silent --output /dev/null "$URL"; then
    echo "API healthy at $URL (attempt $attempt)."
    exit 0
  fi
  sleep 2
done

echo "API did not become healthy at $URL after $ATTEMPTS attempts." >&2
exit 1
