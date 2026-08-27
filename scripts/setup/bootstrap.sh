#!/usr/bin/env bash
# Fresh-machine setup: prove the local stack runs from documented commands
# only (handbook §5.3, Task P0-W1-09/P1-W3-23).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

echo "== JAHAZI local setup =="

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example (local placeholder secrets only)."
else
  echo ".env already exists, leaving it untouched."
fi

command -v docker >/dev/null || { echo "Docker is required: https://docs.docker.com/get-docker/"; exit 1; }
docker compose version >/dev/null || { echo "Docker Compose plugin is required."; exit 1; }

echo "Building and starting PostgreSQL + API..."
docker compose up --build -d

echo "Waiting for services to become healthy..."
./scripts/development/wait_for_health.sh

echo "Applying database migrations..."
docker compose run --rm api alembic upgrade head

echo
echo "Setup complete."
echo "  API:    http://localhost:${API_PORT:-8000}/health"
echo "  Docs:   http://localhost:${API_PORT:-8000}/docs"
echo "Next: cd apps/jahazi_app && flutter pub get && flutter run --dart-define=JAHAZI_API_BASE_URL=http://localhost:8000"
