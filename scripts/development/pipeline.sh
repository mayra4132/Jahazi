#!/usr/bin/env bash
# One entry point for the local data pipeline stages (Task P1-W3-16).
# Each stage shells out to the jahazi-data CLI. Stages not yet implemented
# by the Content and Data Lead print a clear message instead of silently
# doing nothing - update the STAGE_CMDS map below as jahazi_data grows
# real scrape/normalize/deduplicate/validate/load subcommands.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../services/data_pipeline"

STAGE="${1:-}"
shift || true

usage() {
  cat >&2 <<'EOF'
Usage: scripts/development/pipeline.sh <stage> [args...]

Stages:
  check-workspace   Verify required config/data directories exist.
  scrape SOURCE     Run one source scraper and store a raw snapshot.
  normalize         Convert raw snapshots into the JAHAZI schema.
  deduplicate       Remove duplicate records from normalized output.
  validate          Validate required fields on deduplicated records.
  load TARGET_ENV   Upsert validated records into the target database.
EOF
}

require_venv() {
  if [ ! -d .venv ]; then
    echo "Creating pipeline virtualenv (.venv)..."
    python3 -m venv .venv
  fi
  # shellcheck disable=SC1091
  source .venv/bin/activate
  pip install --quiet -r requirements-dev.txt
  pip install --quiet -e .
}

case "$STAGE" in
  check-workspace)
    require_venv
    jahazi-data check-workspace
    ;;
  scrape|normalize|deduplicate|validate)
    echo "TODO: '$STAGE' is not implemented in services/data_pipeline yet." >&2
    echo "Owner: Content and Data Lead (see docs/data_sources/scraping_runbook.md)." >&2
    exit 1
    ;;
  load)
    TARGET_ENV="${1:-}"
    if [ "$TARGET_ENV" != "local" ] && [ "$TARGET_ENV" != "staging" ]; then
      echo "Usage: scripts/development/pipeline.sh load {local|staging}" >&2
      exit 1
    fi
    echo "TODO: database loader (services/data_pipeline/src/jahazi_data/load) is not implemented yet." >&2
    echo "Owner: Content and Data Lead. Target was: $TARGET_ENV" >&2
    exit 1
    ;;
  *)
    usage
    exit 1
    ;;
esac
