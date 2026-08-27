"""Validation shared by retrieval indexing and querying."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from math import isfinite

from ai.contracts import AIAttraction, RetrievalResult
from ai.exceptions import AIRetrievalError, AIValidationError


def require_unique_attraction_ids(attractions: Sequence[AIAttraction]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for attraction in attractions:
        if attraction.id in seen:
            duplicates.add(attraction.id)
        seen.add(attraction.id)
    if duplicates:
        values = ", ".join(sorted(duplicates))
        raise AIValidationError(f"Duplicate attraction IDs supplied: {values}.")


def validate_embeddings(
    embeddings: Sequence[Sequence[float]], expected_count: int
) -> None:
    if len(embeddings) != expected_count:
        raise AIRetrievalError(
            "Embedding provider returned "
            f"{len(embeddings)} vectors for {expected_count} texts."
        )
    dimensions: set[int] = set()
    for vector in embeddings:
        if not vector:
            raise AIRetrievalError("Embedding provider returned an empty vector.")
        if not all(isfinite(value) for value in vector):
            raise AIRetrievalError("Embedding provider returned a non-finite value.")
        dimensions.add(len(vector))
    if len(dimensions) > 1:
        raise AIRetrievalError("Embedding vectors have inconsistent dimensions.")


def normalize_results(
    results: Iterable[RetrievalResult],
    limit: int,
    allowed_attraction_ids: set[str] | None,
) -> list[RetrievalResult]:
    """Validate grounding, reject malformed scores, and remove duplicate IDs."""

    normalized: list[RetrievalResult] = []
    seen: set[str] = set()
    for result in results:
        if result.score is not None and not isfinite(result.score):
            raise AIRetrievalError(
                f"Retrieval result {result.attraction_id!r} has an invalid score."
            )
        metadata_id = result.metadata.get("attraction_id")
        if metadata_id is not None and str(metadata_id) != result.attraction_id:
            raise AIRetrievalError(
                f"Retrieval result {result.attraction_id!r} has mismatched metadata."
            )
        if (
            allowed_attraction_ids is not None
            and result.attraction_id not in allowed_attraction_ids
        ):
            raise AIRetrievalError(
                f"Retrieval returned unknown attraction ID {result.attraction_id!r}."
            )
        if result.attraction_id in seen:
            continue
        seen.add(result.attraction_id)
        normalized.append(result)
        if len(normalized) == limit:
            break
    return normalized

