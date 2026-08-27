#!/usr/bin/env bash
# Backs up a PostgreSQL database to a timestamped custom-format dump.
#
# Local (default): dumps the Docker Compose `db` service.
# Staging/production: pass a DATABASE_URL and this script dumps that
# instead - run it from a machine/runner with network access and the
# recovery credentials (handbook §13, Task P1-W3-08).
#
# Usage:
#   infrastructure/backups/backup.sh                # local, via docker compose
#   DATABASE_URL=postgresql://... infrastructure/backups/backup.sh staging
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

TARGET_ENV="${1:-local}"
ARCHIVE_DIR="infrastructure/backups/archive"
mkdir -p "$ARCHIVE_DIR"

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${ARCHIVE_DIR}/${TARGET_ENV}_${TIMESTAMP}.dump"

if [ -n "${DATABASE_URL:-}" ]; then
  echo "Backing up ${TARGET_ENV} database via DATABASE_URL to ${OUT_FILE}..."
  pg_dump --format=custom --file="$OUT_FILE" "$DATABASE_URL"
else
  echo "Backing up local Docker database to ${OUT_FILE}..."
  docker compose exec -T db pg_dump \
    --format=custom \
    --username="${POSTGRES_USER:-jahazi}" \
    --dbname="${POSTGRES_DB:-jahazi}" \
    > "$OUT_FILE"
fi

SIZE="$(du -h "$OUT_FILE" | cut -f1)"
echo "Backup complete: $OUT_FILE ($SIZE)"
echo "$OUT_FILE"
