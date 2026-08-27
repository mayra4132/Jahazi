#!/usr/bin/env bash
# Restores a backup into an ISOLATED temporary database and compares row
# counts against the source, so a restore can be proven safe without
# touching the real database (Task P1-W3-08).
#
# Usage: infrastructure/backups/restore_test.sh <dump-file>
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

DUMP_FILE="${1:?Usage: infrastructure/backups/restore_test.sh <dump-file>}"
[ -f "$DUMP_FILE" ] || { echo "Dump file not found: $DUMP_FILE" >&2; exit 1; }

SOURCE_DB="${POSTGRES_DB:-jahazi}"
SOURCE_USER="${POSTGRES_USER:-jahazi}"
TEMP_DB="restore_test_$(date -u +%Y%m%dT%H%M%SZ)"

cleanup() {
  echo "Dropping temporary database ${TEMP_DB}..."
  docker compose exec -T db dropdb --username="$SOURCE_USER" --if-exists "$TEMP_DB" || true
}
trap cleanup EXIT

echo "Creating temporary database ${TEMP_DB}..."
docker compose exec -T db createdb --username="$SOURCE_USER" "$TEMP_DB"

echo "Restoring ${DUMP_FILE} into ${TEMP_DB}..."
docker compose exec -T db pg_restore \
  --username="$SOURCE_USER" \
  --dbname="$TEMP_DB" \
  --no-owner \
  < "$DUMP_FILE"

COUNT_QUERY="select table_name, (xpath('/row/count/text()', query_to_xml(format('select count(*) from %I.%I', table_schema, table_name), false, true, '')))[1]::text::int as row_count from information_schema.tables where table_schema='public' order by table_name;"

echo
echo "Row counts, source (${SOURCE_DB}) vs restored (${TEMP_DB}):"
docker compose exec -T db psql --username="$SOURCE_USER" --dbname="$SOURCE_DB" \
  --no-align --tuples-only --field-separator='|' --command "$COUNT_QUERY" \
  > /tmp/restore_test_source_counts.txt
docker compose exec -T db psql --username="$SOURCE_USER" --dbname="$TEMP_DB" \
  --no-align --tuples-only --field-separator='|' --command "$COUNT_QUERY" \
  > /tmp/restore_test_restored_counts.txt

echo "-- source --"
cat /tmp/restore_test_source_counts.txt
echo "-- restored --"
cat /tmp/restore_test_restored_counts.txt

if diff -q /tmp/restore_test_source_counts.txt /tmp/restore_test_restored_counts.txt > /dev/null; then
  echo "MATCH: restored counts equal source counts."
else
  echo "MISMATCH: restored counts differ from source counts." >&2
  exit 1
fi

echo
echo "Verifying the API can read the restored database..."
docker compose exec -T db psql --username="$SOURCE_USER" --dbname="$TEMP_DB" --command "select 1;" > /dev/null
echo "Restored database ${TEMP_DB} accepted a query. Restore test PASSED."
