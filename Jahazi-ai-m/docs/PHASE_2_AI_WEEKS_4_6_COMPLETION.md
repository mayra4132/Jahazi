# JAHAZI AI Phase 2 — Weeks 4–6 Completion Evidence

Owner: Maryam Mohammed Khamis  
Source: `JAHAZI_Phases_2_3_4_Task_Assignments.xlsx`

## P2-W04-10 — Retrieval documents and embedding pipeline

Status: code complete; normalized-data reviewer acceptance remains external.

- `backend/ai/retrieval_pipeline/chunking.py` creates deterministic attraction
  and travel-knowledge chunks with stable IDs, SHA-256 hashes, and source
  metadata.
- `backend/ai/retrieval_pipeline/indexing.py` validates embedding dimensions
  and upserts through provider-neutral ports.
- `backend/scripts/prepare_ai_corpus.py` validates an approved normalized JSON
  handoff and writes a deterministic embedding-ready JSONL corpus.
- Duplicate IDs across attraction and knowledge sections fail closed.

Run the corpus script from `backend`:

```powershell
python scripts\prepare_ai_corpus.py approved_ai_records.json ai_corpus.jsonl
```

The approved input shape is:

```json
{
  "attractions": [{"id": "...", "name": "...", "category": "...", "area": "...", "description": "..."}],
  "knowledge": [{"id": "...", "content": "...", "source": {"record_id": "..."}}]
}
```

## P2-W05-08 — Constrained itinerary generation

Status: code complete; backend endpoint/provider integration remains external.

- Uses only supplied approved attraction candidates.
- Produces and parses strict structured JSON.
- Validates day count, consecutive days, IDs, names, areas, known costs,
  duplicate attractions, totals, and budget.
- Rebuilds source references from approved records.
- Retries invalid provider output within a configured limit.

## P2-W05-09 — Grounded assistant retrieval

Status: code complete; conversation/retrieval adapters remain external.

- Builds guarded, versioned prompts from supplied approved context.
- Validates every attraction and knowledge citation.
- Rejects unknown citations, off-topic prompts, explicit injection attempts,
  unsafe requests, and insufficient context with controlled responses.
- Does not call the provider when deterministic screening already decides the
  response.

## P2-W06-09 — Ranking and constraint validation

Status: code complete; usefulness review against staging data remains external.

- Deterministically ranks candidates by interests, preferred areas, proximity,
  known opening information, and known cost.
- Excludes an individually over-budget attraction.
- Penalizes repeated categories and areas to improve shortlist diversity.
- Rejects incomplete origin coordinates and explicit opening-slot conflicts.
- Continues to reject duplicate itinerary activities and inconsistent totals.

## Automated evidence

Run from `backend`:

```powershell
python -m pytest tests -q
```

External sign-off still requires the normalized data handoff, concrete backend
and vector/provider adapters, staging execution, and Backend Lead/QA review.
Those results must not be fabricated from the ten-record prototype dataset.
