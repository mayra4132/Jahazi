# JAHAZI Decision Log

## DEC-001 - Monorepo

- Date: 2026-07-20
- Status: Accepted
- Decision: Use one GitHub repository named `jahazi` for the Flutter app, FastAPI backend, data pipeline, shared packages, infrastructure, documentation, and tests.

## DEC-002 - Client Architecture

- Date: 2026-07-20
- Status: Accepted
- Decision: Use one Flutter project for Android and the Flutter web admin console, with `go_router` for navigation and Riverpod for state management.

## DEC-003 - Backend And Database

- Date: 2026-07-20
- Status: Accepted
- Decision: Use Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16, and pgvector.

## DEC-004 - Security Boundary

- Date: 2026-07-20
- Status: Accepted
- Decision: All client data and AI operations pass through FastAPI. Clients do not access PostgreSQL or AI providers directly.

## DEC-005 - Tourism Data Pipeline

- Date: 2026-07-20
- Status: Accepted
- Decision: Keep Booking.com, Tripadvisor, and Airbnb adapters separate and process records through parse, normalize, deduplicate, validate, provenance, and idempotent load stages.

## DEC-006 - Protected Data

- Date: 2026-07-20
- Status: Accepted
- Decision: Bulk raw, interim, and processed datasets remain outside Git. Only reviewed seed records and test fixtures may be committed.

