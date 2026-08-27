# JAHAZI AI Architecture â€” Phase 1 Contracts and Boundaries

Owner: AI Engineer  
Scope: contracts, ports, provider abstraction, and integration boundaries

## Boundary rule

The AI module owns AI inputs and outputs, prompt/provider boundaries,
retrieval orchestration, grounding rules, validation, safety, and evaluation.
It does not own HTTP routes, authentication, database schemas or migrations,
data scraping, conversation persistence, vector infrastructure, deployment,
production secrets, or frontend behavior.

External systems connect through typed ports under `backend/ai/ports`. The AI
module intentionally provides no temporary database, vector-store,
conversation-store, telemetry, route, or deployment implementation.

## Public contracts

- `AIAttraction`: approved attraction information required by AI operations.
- `AIRequest` / `AIResponse`: provider-neutral generation boundary.
- `RetrievalQuery` / `RetrievalResult`: semantic retrieval boundary.
- `EmbeddingRecord` / `IndexingReport`: vector indexing boundary.
- `ItineraryRequest` / `ItineraryResponse`: structured planner boundary.
- `AssistantRequest` / `AssistantResponse`: grounded assistant boundary.
- `ConversationMessage`, `KnowledgeRecord`, and `SourceReference`: context and
  traceability boundaries.

Contracts are AI-facing integration shapes, not persistence schemas.

## Integration ports and owners

| Port | Required integration | Expected owner |
|---|---|---|
| `AttractionSource` | Map approved active database records to `AIAttraction` | Backend/Data |
| `VectorStore` | Persist and query embeddings using approved infrastructure | Backend Lead/DevOps |
| `EmbeddingProvider` | Generate vectors using the approved model | AI/DevOps configuration |
| `ConversationSource` | Supply recent authorized conversation history | Backend Developer |
| `AITelemetry` | Record safe latency, failure, and cost metadata | DevOps |

Implementations are supplied through dependency injection. AI services must not
import database repositories, backend routes, authentication modules, or
provider-specific infrastructure directly.

## Provider behavior

`FakeAIProvider` remains a real AI-owned Phase 0 deliverable. It is deterministic
and requires no credential, paid service, or network access. Other providers
must implement `AIProvider` and normalize their responses into `AIResponse`.

## Stable errors

Consumers should handle exceptions from `backend/ai/exceptions.py` rather than
SDK- or infrastructure-specific exceptions. Integration adapters are
responsible for translating their native failures into these stable errors.

## Integration readiness checklist

- Map official records without changing the `AIAttraction` contract silently.
- Preserve stable attraction and source identifiers.
- Supply external implementations explicitly; do not select hidden fallbacks.
- Keep credentials and provider secrets outside source control.
- Do not report staging, database, or vector integration as complete until the
  responsible implementation is connected and tested.
- Coordinate contract changes before merging downstream integrations.

