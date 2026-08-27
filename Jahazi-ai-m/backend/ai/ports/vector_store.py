"""Vector persistence port implemented after infrastructure is approved."""

from typing import Protocol

from ai.contracts import EmbeddingRecord, RetrievalFilters, RetrievalResult


class VectorStore(Protocol):
    async def upsert(self, records: list[EmbeddingRecord]) -> int: ...

    async def search(
        self,
        query_embedding: list[float],
        limit: int,
        filters: RetrievalFilters | None = None,
    ) -> list[RetrievalResult]: ...

