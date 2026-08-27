# JAHAZI AI Phase 1 Evidence

Owner: Maryam Mohammed Khamis  
Tasks: `P1-W2-20`, `P1-W3-11`

## Week 2: staging records in test mode

- `backend/ai/staging.py` reads active records from the official `attractions`
  table through `DATABASE_URL`.
- No credential is stored in source code. `.env.example` documents the variable.
- Records are formatted deterministically and retain the official attraction ID.
- `AI_PROVIDER=fake` remains the default and needs no paid API or network access.
- Unit tests cover stable formatting, source-ID retention, required fields, and
  missing database configuration.

## Week 3: embeddings and retrieval smoke test

Run from the project root after staging access is configured:

```powershell
python backend/scripts/ingest_staging_attractions.py
```

The command refuses samples below 20, creates deterministic chunks, upserts
vectors using attraction IDs, and runs a representative Zanzibar retrieval
query. Because Chroma uses `upsert`, rerunning updates the same IDs instead of
creating duplicates. Vector metadata retains `source_identifier` and
`source_url` when staging supplies them, allowing results to be reconciled with
the official source record.

## Phase 2 missing data and risks

- `interests`/tags and exact numeric prices are not in the official attraction
  schema; Phase 2 must not infer them from `price_band`.
- Opening information, coordinates, source URLs, and descriptions may be null.
- Only active records are indexed; a separate approval state needs a team decision.
- `source_identifier` must remain stable across reloads for traceability.
- Production vector storage is expected to move to PostgreSQL/pgvector; Chroma
  is the deterministic Phase 1 test substitute.

## Evidence still requiring shared staging

The repository proves formatting, validation, fake mode, and idempotency in
tests. Final evidence must attach staging output showing at least 20 real IDs
and the smoke-query results. This cannot be manufactured from the 10-record
local prototype file.
