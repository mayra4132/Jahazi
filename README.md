# JAHAZI

## 📖 Overview

Jahazi is a smart tourism mobile application designed to support tourists before and during their visit to Zanzibar. The platform aims to bring travel planning, local service discovery, tourism information, AI assistance and vendor visibility into one centralized mobile experience.

The application will help tourists explore Zanzibar attractions, hotels, restaurants, tours, taxis, events, festivals, and cultural experiences. Users will be able to generate personalized travel plans based on their budget, trip duration, interests, and preferences. Jahazi will also include an AI-powered travel assistant to answer tourism-related questions, suggest places to visit, support translation, and help visitors navigate Zanzibar more confidently.

## Current repository

```text
jahazi/
├── docs/
├── services/
│   └── api/
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

See `services/api/README.md` for local startup and API routes, and `docs/STRUCTURE_AUDIT.md` for the implementation audit.

## Docker

```bash
docker compose up --build
```

The API is served on port `8000`, and PostgreSQL is exposed on host port `3310` (container port `5432`).


JAHAZI is a smart tourism platform for Zanzibar. It helps tourists discover attractions, services, and events; build grounded itineraries from verified database records; ask tourism questions through an AI assistant; save plans and favourites; and navigate locations on a map.

The platform also supports vendor listing applications and a Flutter web administration console for content approval and activity summaries.

## Architecture

- `apps/jahazi_app` - Flutter Android application and Flutter web admin console.
- `services/api` - FastAPI security boundary and application backend.
- `services/data_pipeline` - Tourism scraping, normalization, deduplication, validation, provenance, and loading.
- `data` - Local data workspace and reviewed demonstration seeds.
- `docs` - Architecture, API, database, data-source, design, testing, and demonstration documentation.
- `infrastructure` - Deployment, monitoring, backups, and Docker configuration.

The Flutter client never connects directly to PostgreSQL or an AI provider.

## Technology

- Flutter and Dart with `go_router` and Riverpod.
- Python 3.12 with FastAPI.
- PostgreSQL 16 with pgvector.
- SQLAlchemy 2.0 and Alembic.
- Docker Compose for local services.

## Local Backend

Fastest path, from a clean checkout:

```text
make setup
```

This copies `.env.example` to `.env`, builds and starts PostgreSQL and the
API with Docker Compose, waits for both to report healthy, and applies
database migrations. Equivalent manual steps:

1. Copy `.env.example` to `.env` and replace local placeholder secrets.
2. Start PostgreSQL and the API:

   ```text
   docker compose up --build
   ```

3. Apply database migrations:

   ```text
   docker compose run --rm api alembic upgrade head
   ```

4. Open `http://localhost:8000/health` or `http://localhost:8000/docs`.

### Other common commands

Run `make help` for the full list. Highlights:

```text
make up / make down / make restart   # manage the local Docker stack
make logs                            # tail container logs
make migrate                         # apply new Alembic migrations
make makemigration name="add_x"      # autogenerate a migration
make test                            # backend + data-pipeline test suites
make lint                            # backend + data-pipeline lint/format checks
make db-backup                       # back up the local database
make db-restore-test file=<dump>     # restore a backup into a temp DB and verify it
make db-reset                        # destroy and rebuild the LOCAL database only
```

Data-pipeline stages (`make scrape source=<name>`, `make normalize`,
`make deduplicate`, `make validate`, `make load env=<local|staging>`) are
wired up in `scripts/development/pipeline.sh` and currently print a clear
"not implemented yet" message until the Content and Data Lead lands the
corresponding `jahazi_data` modules.

## Flutter

Install Flutter stable. On the first setup, generate the standard Android and web platform files without replacing the JAHAZI `lib` sources:

```text
cd apps/jahazi_app
flutter create --platforms=android,web --org tz.co.jahazi .
```

Then install dependencies and run the app:

```text
flutter pub get
flutter run --dart-define=JAHAZI_API_BASE_URL=http://localhost:8000
```

Android emulators use `http://10.0.2.2:8000` for a backend running on the host.

## CI/CD

- `.github/workflows/flutter_ci.yml`, `backend_ci.yml`, `data_pipeline_ci.yml`
  run format/lint/test checks on pull requests touching their respective
  paths, and again on `main`.
- `.github/workflows/deploy_staging.yml` builds and publishes the backend
  image on every push to `main`, then deploys to staging and checks
  `/health` once a hosting provider is wired up (see
  `infrastructure/deployment/README.md` - no provider is chosen yet).
- `.github/workflows/release.yml` builds a tagged image and cuts a GitHub
  Release when a `vX.Y.Z` tag is pushed; use `scripts/release/tag_release.sh`.

## Monitoring, backups and deployment

See `infrastructure/monitoring/README.md`, `infrastructure/backups/README.md`,
and `infrastructure/deployment/README.md` for structured logging, Sentry
setup, backup/restore procedure, and the staging/production deployment
runbook.

## Working Rules

Read `AGENTS.md` and `CONTRIBUTING.md` before changing the repository. Every change must map to a Phase Task ID or GitHub issue and reach `main` through an approved pull request.

