# M1 Backend Lead Staging Runbook

## Scope

This runbook proves the Phase 1 backend lead exit path:

- staging can be backed up before schema changes;
- M1 migration constraints and indexes can be applied;
- the complete processed attraction batch can be upserted twice without
  duplicates;
- database counts reconcile with loader reports;
- attraction browsing, category/area filtering and detail traceability work
  through the deployed API;
- embedding storage and recovery expectations are documented.

## Processed Dataset Review

Dataset reviewed: `backend/data/places.json`.

Observed patterns:

- `id` is unique for all records and maps to `source_identifier`.
- `name` is unique for the current batch and maps to a generated `slug`, but
  the durable duplicate-prevention rule remains `source_name` plus
  `source_identifier`.
- `category` and `location` are populated for every record and map to the
  API `category` and `area` filters.
- `source` is populated for every record and maps to `source_name`.

M1 schema changes justified by those patterns:

- non-blank checks for required attraction browse/detail fields;
- non-blank checks for source traceability fields;
- composite index `ix_attractions_active_category_area_name` for active
  category/area filtering with stable name/id ordering.

No free-text index was added for `search` because the current SQLite/MySQL
portable implementation uses `ILIKE`/`LIKE` over a small staging batch. A
full-text index should wait for confirmed production search volume and engine.

## Backup Staging

Use the staging database credentials from the deployment secret store. Do not
commit backup files or credentials.

Example MySQL backup command:

```powershell
mysqldump --single-transaction --routines --triggers --set-gtid-purged=OFF `
  -h <staging-host> -P <port> -u <user> -p <database> `
  > C:\tmp\jahazi_staging_backup_<yyyymmdd_hhmm>.sql
```

Verify the backup exists and is non-empty before migration:

```powershell
Get-Item C:\tmp\jahazi_staging_backup_<yyyymmdd_hhmm>.sql
```

## Apply Migration

From `backend/backend_lead`:

```powershell
$env:DATABASE_URL='<staging-database-url>'
python -m alembic upgrade head
python -m alembic current
```

Expected current revision:

```text
f1a2b3c4d5e6 (head)
```

## Upsert Batch Twice And Reconcile

From `backend/backend_lead`:

```powershell
$env:DATABASE_URL='<staging-database-url>'
python scripts\verify_m1_load.py ..\data\places.json
```

Expected behavior on a clean staging dataset:

- first load inserts every valid processed record;
- second load inserts zero records and skips the unchanged records;
- final attraction count equals the starting count plus first-load inserts;
- final attraction source-record count increases by the same number for new
  records;
- the command prints `PASS: M1 processed batch load reconciled.`

## API Defect And Filter Review

Reviewed API paths:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/sign-in`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/attractions`
- `GET /api/v1/attractions?category=<category>&area=<area>`
- `GET /api/v1/attractions/{attraction_id}`
- `GET /health`
- `GET /health/database`

M1 fix:

- attraction detail now includes `source_identifier` for source
  reconciliation on the phone journey.

## Embedding Storage Review

Current Week 3 embedding workflow reads active database attractions through
`backend/ai/staging.py`, builds deterministic embedding text with attraction
IDs and source identifiers, and stores vectors through the existing Chroma
retrieval path documented in `docs/PHASE_1_AI_COMPLETION.md`.

M1 decision:

- do not add a database vector table in this migration;
- keep source traceability in `source_records` and in the detail API;
- move production vector storage to a separate pgvector or managed-vector
  migration only after the target database engine is confirmed.

## Recovery

If migration fails before data loading:

```powershell
python -m alembic downgrade d23250b760c4
```

If data loading partially fails:

- keep the failed loader output;
- restore from the pre-migration backup if source uniqueness or counts cannot
  be reconciled;
- otherwise fix the invalid processed record and rerun
  `scripts\verify_m1_load.py`, because the loader is idempotent.

MySQL restore example:

```powershell
mysql -h <staging-host> -P <port> -u <user> -p <database> `
  < C:\tmp\jahazi_staging_backup_<yyyymmdd_hhmm>.sql
```

## Physical Phone Proof

On a physical Android phone connected to the deployed staging API:

1. Open the app using the staging API base URL.
2. Register a new test user.
3. Sign in with that user.
4. Close and reopen the app to verify the user remains signed in via refresh.
5. Open the attraction list and confirm real Zanzibar records are returned.
6. Apply a category filter, then an area filter.
7. Open one attraction detail record.
8. Confirm the detail `id`, `source_name`, and `source_identifier` match the
   database record loaded from the processed batch.

M1 is complete when those steps pass without manually editing local phone
state or staging database rows.
