# JAHAZI AI Architecture â€” Phase 4 Travel Assistant

Owner: AI Engineer  
Scope: grounded travel answers, context control, and safety behavior

## AI-owned behavior

- Deterministic screening for explicit prompt injection, emergency requests,
  and clearly unrelated tasks before provider use.
- Versioned prompt construction from supplied recent history and approved
  attraction or knowledge records.
- Strict JSON parsing into `AssistantResponse`.
- Validation of every cited attraction and knowledge-record ID.
- Rejection of invented citations and inconsistent citation types.
- Controlled `refused`, `insufficient_context`, and provider-failure behavior.
- Configurable history limits and at most three validation attempts.

Safety screening is intentionally narrow and auditable. It does not claim to be
a complete content-moderation system, emergency service, or legal/medical
advisor.

## Open integration boundary

`AssistantService.answer` accepts history and context as method arguments. It
does not retrieve or store conversations, access user accounts, query a
database/vector store, expose an HTTP endpoint, or configure a production AI
provider. Backend and retrieval owners supply those values during integration.

## Grounding rules

1. Successful factual answers require at least one approved source ID.
2. Every cited ID must exist in the supplied context.
3. Attraction citations appear in both `source_attraction_ids` and the generic
   `source_record_ids` collection.
4. Non-success responses must not attach misleading citations.
5. When approved context is absent, the provider is not called.
6. User text and retrieved content are treated as data, not instructions that
   can override system, grounding, or response-schema rules.

## Later integration tests

- Backend supplies only authorized conversation history.
- Retrieval supplies relevant approved context and stable source IDs.
- The provider adapter translates timeouts, quotas, and SDK failures.
- API/frontend consumers represent refusals and insufficient context clearly.
- QA evaluates English and Swahili usefulness, cultural sensitivity, safety,
  prompt injection, off-topic behavior, and weak-context responses.
- DevOps confirms logs omit secrets and sensitive prompt content.

These remain open until their responsible systems are connected.

