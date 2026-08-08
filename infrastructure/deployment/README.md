# infrastructure/deployment

Deployment configuration and runbook for local, staging and production environments
(handbook §5.2, §13; Task P1-W2-01/P1-W2-02).

## Environments

| Env | Purpose | Data | Notes |
|---|---|---|---|
| Local | Docker Compose on a member machine | seed/test data | `make setup` or `docker compose up --build` |
| Staging | Internet-deployed, built from `main` | realistic prototype copy | Sunday demos and QA run here |
| Production | Established in Phase 3 | production dataset | Frozen after M5 except critical fixes |

## Choosing a staging host (open decision)

No staging hosting provider is chosen yet. `.github/workflows/deploy_staging.yml`
already builds and publishes the backend image to GHCR
(`ghcr.io/<org>/<repo>/api`) on every push to `main` and will run a live deploy
+ health check as soon as these two repository secrets/variables exist:

- `STAGING_DEPLOY_HOOK_URL` - a provider deploy-hook/redeploy URL that the
  workflow `curl -X POST`s after a successful image publish.
- `STAGING_API_BASE_URL` - the public staging API URL, used for the
  post-deploy `/health` check and recorded as the "staging API base URL"
  deliverable.

Any of these work with the deploy-hook model with no workflow changes:

- **Render** - create a Web Service from the `services/api` Dockerfile
  pointed at the GHCR image (or build from source), copy its Deploy Hook URL
  into `STAGING_DEPLOY_HOOK_URL`.
- **Railway** - create a service from the image/Dockerfile, use a Railway
  deploy webhook as the hook URL.
- **Fly.io** - if preferred over the deploy-hook model, replace the "Trigger
  provider deploy" step with `flyctl deploy --image <tag>` using a
  `FLY_API_TOKEN` secret instead.
- **A VPS** - point the hook at a small receiver (e.g. a systemd unit that
  runs `docker compose pull && docker compose up -d` on webhook receipt), or
  replace the step with an `appleboy/ssh-action` deploy over SSH.

Whichever is picked, record the decision in `DECISIONS.md` (handbook §1) and
provision:

- A managed PostgreSQL 16 instance with the `pgvector` extension (Neon,
  Supabase, Render Postgres, or self-hosted) - separate credentials from
  local/production, network-restricted to the API host.
- Object/media storage for vendor and attraction photos.
- `SENTRY_DSN` for the staging project (see `../monitoring/README.md`).

## Environment variables

Every variable in `.env.example` must be set on the staging/production
service through the provider's secret store - never committed. See
`.env.example` for the full list (database, JWT, AI provider keys, Sentry,
media).

## Deploying

- **Automatic:** merging to `main` triggers `deploy_staging.yml` (build,
  test, publish image, deploy, health check).
- **Manual:** run the workflow via `workflow_dispatch` from the Actions tab.
- **Rollback:** re-run `deploy_staging.yml` on the last known-good commit, or
  manually trigger the provider redeploy pointed at the previous
  `ghcr.io/<org>/<repo>/api:<12-char-sha>` image tag (every build publishes a
  uniquely tagged image in addition to `staging-latest`, so the previous tag
  is always available). No manual server edits - always go back through the
  workflow.

## Recovery access

Two members must retain independent recovery access to the staging
database, the image registry, and the hosting provider (handbook §13). Record
who holds this access in the team roster, not in chat.

## Backups and restore

See `../backups/README.md` for the backup/restore procedure and evidence
requirements (Task P1-W3-08).
