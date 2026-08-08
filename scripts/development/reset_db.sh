#!/usr/bin/env bash
# Destroys and rebuilds the LOCAL database only. Refuses to run unless an
# explicit environment name is confirmed, and refuses anything but "local"
# outright - staging/production resets are never scripted here (Task
# P1-W3-16: "destructive reset commands require explicit environment
# selection").
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

TARGET_ENV="${1:-}"

if [ "$TARGET_ENV" != "local" ]; then
  cat >&2 <<'EOF'
Refusing to run.

Usage: scripts/development/reset_db.sh local

This script only ever resets the local Docker Postgres volume. There is no
scripted staging/production reset: those require a person with recovery
access to run a manual, reviewed procedure (see
infrastructure/deployment/README.md).
EOF
  exit 1
fi

read -r -p "Type 'local' again to confirm dropping the local database volume: " confirm
if [ "$confirm" != "local" ]; then
  echo "Aborted."
  exit 1
fi

echo "Stopping stack and removing local volumes..."
docker compose down -v

echo "Starting a fresh database..."
docker compose up -d db
./scripts/development/wait_for_health.sh 1 >/dev/null 2>&1 || true

echo "Starting API and applying migrations..."
docker compose up -d api
./scripts/development/wait_for_health.sh
docker compose run --rm api alembic upgrade head

echo "Local database reset complete."
