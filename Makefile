.PHONY: help setup up down restart logs ps health migrate makemigration \
        test test-backend test-pipeline lint lint-backend lint-pipeline format \
        pipeline-check-workspace scrape normalize deduplicate validate load \
        db-reset db-backup db-restore-test

help:
	@echo "JAHAZI development commands"
	@echo "  make setup                 Fresh-machine bootstrap (env file, docker, migrate)"
	@echo "  make up / down / restart   Manage the local Docker stack"
	@echo "  make logs / ps / health    Inspect the local stack"
	@echo "  make migrate               Apply Alembic migrations"
	@echo "  make makemigration name=x  Autogenerate a new migration"
	@echo "  make test                  Run backend + pipeline test suites"
	@echo "  make lint                  Run backend + pipeline lint/format checks"
	@echo "  make db-backup             Back up the local database"
	@echo "  make db-restore-test file=infrastructure/backups/archive/x.dump"
	@echo "                              Restore a backup into a temp DB and verify it"
	@echo "  make db-reset              Destroy and rebuild the LOCAL database only"
	@echo "  make pipeline-check-workspace / scrape / normalize / deduplicate / validate / load"
	@echo "                              Data pipeline stages (scripts/development/pipeline.sh)"

setup:
	./scripts/setup/bootstrap.sh

up:
	docker compose up --build -d
	./scripts/development/wait_for_health.sh

down:
	docker compose down

restart: down up

logs:
	docker compose logs -f

ps:
	docker compose ps

health:
	./scripts/development/wait_for_health.sh

migrate:
	docker compose run --rm api alembic upgrade head

makemigration:
	docker compose run --rm api alembic revision --autogenerate -m "$(name)"

test-backend:
	cd services/api && python -m pip install --quiet -r requirements-dev.txt && python -m pytest

test-pipeline:
	cd services/data_pipeline && python -m pip install --quiet -r requirements-dev.txt && python -m pip install --quiet -e . && python -m pytest

test: test-backend test-pipeline

lint-backend:
	cd services/api && python -m ruff check . && python -m ruff format --check .

lint-pipeline:
	cd services/data_pipeline && python -m ruff check . && python -m ruff format --check .

lint: lint-backend lint-pipeline

format:
	cd services/api && python -m ruff format .
	cd services/data_pipeline && python -m ruff format .

pipeline-check-workspace:
	./scripts/development/pipeline.sh check-workspace

scrape:
	./scripts/development/pipeline.sh scrape $(source)

normalize:
	./scripts/development/pipeline.sh normalize

deduplicate:
	./scripts/development/pipeline.sh deduplicate

validate:
	./scripts/development/pipeline.sh validate

load:
	./scripts/development/pipeline.sh load $(env)

db-backup:
	./infrastructure/backups/backup.sh $(if $(env),$(env),local)

db-restore-test:
	./infrastructure/backups/restore_test.sh $(file)

db-reset:
	./scripts/development/reset_db.sh local
