# JAHAZI Repository Instructions

## Authority

The JAHAZI Internal Project Handbook v1.1 governs scope, architecture, repository structure, roles, and delivery rules. The approved phase workbook governs dated tasks and assignees.

## Architecture

- Keep the Flutter client under `apps/jahazi_app`.
- Keep the FastAPI backend under `services/api`.
- Keep scraping and ingestion under `services/data_pipeline`.
- The client must never connect directly to PostgreSQL or an AI provider.
- Keep HTTP routes thin. Put business rules in backend service modules.
- Every database schema change requires an Alembic migration.
- Do not create architecture folders unless a real file belongs in them.

## Data And Security

- Never commit secrets, real `.env` files, credentials, tokens, certificates, database backups, or private user data.
- Never commit bulk raw, interim, or processed tourism datasets.
- Preserve source URL, source ID, scrape timestamp, and run provenance for imported records.
- Never invent missing tourism facts or silently merge uncertain duplicates.
- Store passwords only as secure hashes and never log them.

## Quality

- Every change must map to a Task ID or GitHub issue.
- Add or update focused tests with behavior changes.
- Flutter screens require loading, success, empty where applicable, and retryable error states.
- API behavior must cover valid, invalid, and unauthenticated requests where applicable.
- Run the narrowest relevant checks before broader validation.

## Commands

- Start local services: `docker compose up --build`
- Apply migrations: `docker compose run --rm api alembic upgrade head`
- Backend tests: `docker compose run --rm api pytest`
- Backend lint: `docker compose run --rm api ruff check .`
- Flutter dependencies: `cd apps/jahazi_app && flutter pub get`
- Flutter analyze: `cd apps/jahazi_app && flutter analyze`
- Flutter tests: `cd apps/jahazi_app && flutter test`

