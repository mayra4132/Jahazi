# infrastructure/monitoring

Monitoring configuration so frontend and backend failures are traceable
(handbook §5.2; Task P1-W3-15).

## Backend

- Structured JSON logs: `services/api/app/core/logging.py` configures the
  root logger to emit one JSON object per line (`timestamp`, `level`,
  `logger`, `message`, `environment`, `version`, `commit`) so a log
  aggregator (or plain `docker compose logs`) can be filtered/queried.
- Error monitoring: `services/api/app/core/monitoring.py` initialises Sentry
  when `SENTRY_DSN` is set. It tags every event with `environment` (from
  `APP_ENV`) and `release` (`jahazi-api@<version>+<commit>`), so a staging
  error can always be traced back to the deployment that produced it.
  Locally, `SENTRY_DSN` is left blank and monitoring is a no-op - this is
  expected and does not fail startup.
- `GET /health` returns `version` and `commit` so a deployed instance can be
  identified without opening the logs.

## Setting up Sentry for staging

1. Create a Sentry project (Anthropic/Sentry account required - not
   something this repo can provision). One project per environment
   (`jahazi-api-staging`, `jahazi-api-production`) is recommended so errors
   don't mix.
2. Copy the DSN into the staging host's environment as `SENTRY_DSN` (never
   commit it - see `.env.example`).
3. Deploy. Confirm wiring by requesting `GET /health/sentry-test` against
   staging, which deliberately raises, then check the error appears in
   Sentry with the correct `environment`, `release`, and timestamp within a
   couple of minutes. Delete/ignore the test event afterwards.

## Locating a failed request (incident runbook)

1. Note the approximate time and, if available, the request's response
   `commit`/`version` header or the deployed version shown at `/health`.
2. In Sentry, filter by `environment:staging` (or `production`) and the time
   window; the `release` tag narrows it to the exact deployed commit.
3. Cross-reference with `docker compose logs api` (local) or the provider's
   log viewer (staging/production) for the same timestamp - the JSON `commit`
   field ties a log line to the same deployment Sentry reported.
4. If the error started at a specific deployment, follow the rollback steps
   in `../deployment/README.md`.

## Frontend

Flutter error monitoring (Sentry Flutter SDK) is added when the application
shell lands (Phase 1/2, frontend-owned); this file will be updated with the
client-side DSN and setup steps at that point.
