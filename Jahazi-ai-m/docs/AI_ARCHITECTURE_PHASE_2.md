# JAHAZI AI Architecture â€” Phase 2 Retrieval

Owner: AI Engineer  
Scope: deterministic retrieval preparation and orchestration

## What the AI module owns

- Deterministic attraction chunks built only from approved contract fields.
- Stable attraction IDs, source identifiers, and SHA-256 content hashes.
- Embedding request orchestration through `EmbeddingProvider`.
- Vector upsert orchestration through `VectorStore`.
- Retrieval query validation, result limits, deduplication, and grounding checks.
- Controlled AI retrieval errors and unit tests at the port boundary.

## What remains open for integration owners

The AI module does not implement a database reader, embedding SDK adapter,
Chroma store, pgvector store, staging credentials, HTTP endpoint, or deployment
configuration. The responsible owners provide implementations of the Phase 1
ports and inject them into `AttractionIndexer` and `RetrievalService`.

## Indexing sequence

1. An integration owner supplies approved `AIAttraction` records.
2. `AttractionIndexer` rejects duplicate attraction IDs.
3. The AI module builds deterministic text and metadata.
4. The injected embedder returns one finite, consistently sized vector per text.
5. The injected vector store upserts records using the attraction ID.
6. An `IndexingReport` records received, upserted, skipped, and failed counts.

No database record is fetched or modified by this workflow.

## Retrieval sequence

1. A validated `RetrievalQuery` enters `RetrievalService`.
2. The injected embedder creates exactly one finite query vector.
3. The injected vector store performs the search and optional filtering.
4. The AI module validates limits, IDs, metadata consistency, scores, and
   duplicates.
5. When the caller supplies allowed attraction IDs, any unknown ID fails closed.

## Required integration tests later

- Approved staging records map successfully to `AIAttraction`.
- The chosen embedding adapter returns stable dimensions.
- Repeated vector upserts update rather than duplicate IDs.
- Real filtering behavior matches `RetrievalFilters`.
- A representative query returns relevant approved attraction IDs.
- Staging failures are translated to stable AI exceptions.

These checks remain integration work and must not be reported as passing until
real implementations and infrastructure are connected.

