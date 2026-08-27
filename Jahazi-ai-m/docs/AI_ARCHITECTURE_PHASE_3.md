# JAHAZI AI Architecture â€” Phase 3 Itinerary Planning

Owner: AI Engineer  
Scope: grounded, structured itinerary generation

## AI-owned behavior

- Versioned, provider-neutral itinerary prompts.
- Strict JSON parsing into the public itinerary contracts.
- Exact trip-day validation and non-empty daily plans.
- Attraction-ID grounding against supplied approved candidates.
- Exact name, area, and known-cost validation.
- Rejection of invented facts, costs, IDs, duplicate activities, and invalid
  totals.
- Canonical source references constructed from approved candidate records.
- At most three configurable validation attempts; two by default.
- Stable errors for insufficient context, invalid output, and provider failure.

## Open integration boundary

`ItineraryService.generate` receives an `ItineraryRequest` and a collection of
approved `AIAttraction` candidates. It does not query a database or vector
store. Retrieval integration later supplies candidates, while backend
integration supplies the validated request and exposes the result through its
own HTTP route.

The service receives an `AIProvider`. No Gemini, OpenAI, secret-management,
network, authentication, persistence, or HTTP implementation is included.

## Grounding rules

1. Every itinerary item must reference a supplied attraction ID.
2. Names and areas must exactly match the supplied record.
3. Numeric costs may appear only when supplied on `AIAttraction` and must match.
4. Unknown costs remain `null`; they are never inferred from `price_band`.
5. The known total must equal the sum of supplied numeric costs.
6. Known costs may not exceed a supplied trip budget.
7. Source references are rebuilt from approved records rather than trusted from
   provider output.

## Later integration tests

- Backend input maps to `ItineraryRequest` without changing its meaning.
- Retrieval supplies suitable approved candidates for the requested interests.
- The selected provider supports the strict structured response reliably.
- Provider timeouts and SDK errors map to the stable AI exceptions.
- Frontend/API consumers handle validation failures and warnings.
- QA reviews usefulness in addition to automated grounding correctness.

These are deliberately left open until the responsible implementations exist.

