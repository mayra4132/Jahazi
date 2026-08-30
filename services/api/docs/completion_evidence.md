# Backend Lead Phase 0 And Phase 1 Completion Evidence

## Phase 0 Foundations

Status: complete and locally demonstrable.

| Responsibility | Evidence |
|---|---|
| Design prototype schema and ER diagram | `docs/database/schema_er.md` |
| Define attraction fields, keys, nullability, indexes, duplicate constraints | `docs/database/schema_er.md`, `docs/database/database_dictionary.md`, `app/models/__init__.py` |
| Create SQLAlchemy models | `app/models/__init__.py` |
| Create initial Alembic migration | `alembic/versions/create_initial_database_schema.py` |
| Prove upgrade, downgrade, re-upgrade on empty database | `tests/verify_migration_cycle.py`, `docs/database/migration_evidence.md` |
| Create FastAPI skeleton, config, logging, DB sessions, router, OpenAPI, `/health` | `app/main.py`, `app/config.py`, `app/core/logging.py`, `app/db/session.py`, `app/api/router.py`, `app/api/routes/health.py` |
| Write API contracts for registration, sign in, refresh, attraction list/detail, pagination and shared errors | `docs/contracts/m0-api-contracts.md`, `app/schemas/*.py`, `app/api/errors.py` |
| Review data schema, AI field needs, Docker stack, folder structure | `docs/database/schema_er.md`, `docs/database/database_dictionary.md`, `docs/m1_staging_runbook.md`, `../../docs/AI_FIELD_MAPPING.md`, `../../compose.yaml`, `README_bl.md` |

## Phase 1 Week 2 Walking Skeleton

Status: implemented and locally verified. Staging execution requires deployed
database credentials.

| Responsibility | Evidence |
|---|---|
| Apply and verify initial migration on staging, inspect tables and indexes, record runbook command | `docs/m1_staging_runbook.md`, `tests/verify_migration_cycle.py` |
| Implement registration, sign-in, session-refresh using JWT and validation behavior | `app/api/routes/auth.py`, `app/services/auth_service.py`, `app/security/tokens.py`, `app/security/passwords.py`, `tests/test_auth.py` |
| Implement idempotent processed-data loader with transaction-safe upserts and inserted/updated/skipped/failed reports | `app/loaders/database_loader.py`, `app/loaders/upsert.py`, `scripts/load_processed.py`, `scripts/verify_m1_load.py`, `tests/test_loader.py` |
| Review Backend Developer attraction list and authentication tests | See review notes below |
| Support first real data load and staging smoke test | `scripts/verify_m1_load.py`, `tests/staging_smoke_test.py`, `docs/m1_staging_runbook.md` |

### Backend Developer Review Notes

- `backend/backend_developer/attractions/attraction_service.py` and tests cover
  pagination metadata and empty-list behavior.
- `backend/backend_developer/attractions/attraction_repository.py` includes
  active-record, search, category, and area filtering concepts.
- Backend lead integrated those concepts against real SQLAlchemy models in
  `app/repositories/attraction_repository.py` and API tests in
  `tests/test_attraction.py`.
- Backend lead uses stable `name, id` ordering instead of developer
  `created_at` ordering so pagination remains deterministic when records share
  import timestamps.
- Backend lead auth tests cover hashed passwords, duplicate email rejection,
  weak password rejection, inactive users, refresh tokens, expired tokens, and
  access-token-as-refresh rejection.

## Phase 1 Week 3 M1 Hardening

Status: implemented and locally verified. Physical-phone proof must be
captured against deployed staging.

| Responsibility | Evidence |
|---|---|
| Add only constraints and indexes justified by processed dataset query and uniqueness patterns | `alembic/versions/m1_query_constraints.py`, `docs/m1_staging_runbook.md` |
| Back up staging, apply migration, upsert validated batch twice, reconcile counts | `docs/m1_staging_runbook.md`, `scripts/verify_m1_load.py` |
| Review attraction detail, category/area filtering, API defects, embedding storage, recovery docs | `tests/test_attraction.py`, `app/schemas/attraction.py`, `docs/m1_staging_runbook.md` |
| Ensure physical phone can authenticate and read traceable database records through deployed API | `docs/m1_staging_runbook.md` physical-phone proof checklist |

## Verification Commands

Run from `backend/backend_lead`:

```powershell
python -m pytest tests -q
$env:DATABASE_URL='sqlite:///C:/tmp/jahazi_migration_check.sqlite'
python tests\verify_migration_cycle.py
python scripts\verify_m1_load.py ..\data\places.json
python -m py_compile app\models\__init__.py app\main.py app\loaders\upsert.py scripts\verify_m1_load.py
```

Expected result:

- test suite passes;
- Alembic reports head `f1a2b3c4d5e6`;
- first processed-data load inserts the valid batch;
- second processed-data load skips unchanged records;
- attraction and source-record counts reconcile with the load reports.

## Remaining External Evidence

The codebase cannot by itself prove that a physical Android phone completed
the deployed staging journey. M1 sign-off should attach a dated staging run
showing:

- backup file path and size;
- `alembic current` output;
- `verify_m1_load.py` output;
- phone registration/sign-in/refresh/list/filter/detail results;
- one detail record matched to database `id`, `source_name`, and
  `source_identifier`.
