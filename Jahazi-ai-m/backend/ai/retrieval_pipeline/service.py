"""Validated semantic retrieval through injected AI integration ports."""

from __future__ import annotations

from ai.contracts import RetrievalQuery, RetrievalResult
from ai.exceptions import AIRetrievalError
from ai.ports import EmbeddingProvider, VectorStore

from .validation import normalize_results, validate_embeddings


class RetrievalService:
    def __init__(
        self,
        embedder: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    async def search(
        self,
        query: RetrievalQuery,
        *,
        allowed_attraction_ids: set[str] | None = None,
    ) -> list[RetrievalResult]:
        embeddings = await self._embedder.embed([query.text])
        validate_embeddings(embeddings, expected_count=1)
        results = await self._vector_store.search(
            query_embedding=list(embeddings[0]),
            limit=query.limit,
            filters=query.filters,
        )
        if len(results) > query.limit:
            raise AIRetrievalError(
                "Vector store returned more results than the requested limit."
            )
        return normalize_results(
            results,
            limit=query.limit,
            allowed_attraction_ids=allowed_attraction_ids,
        )

