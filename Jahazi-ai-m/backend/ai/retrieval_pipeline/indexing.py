"""Indexing orchestration without owning data or vector infrastructure."""

from __future__ import annotations

from collections.abc import Sequence

from ai.contracts import AIAttraction, EmbeddingRecord, IndexingReport, KnowledgeRecord
from ai.exceptions import AIRetrievalError
from ai.ports import EmbeddingProvider, VectorStore

from .chunking import build_attraction_chunk, build_knowledge_chunk
from .validation import require_unique_attraction_ids, validate_embeddings


class AttractionIndexer:
    """Turn supplied approved records into vectors through injected ports."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    async def index(
        self, attractions: Sequence[AIAttraction]
    ) -> IndexingReport:
        records = list(attractions)
        if not records:
            return IndexingReport(received=0, upserted=0)

        require_unique_attraction_ids(records)
        chunks = [build_attraction_chunk(item) for item in records]
        embeddings = await self._embedder.embed([chunk.text for chunk in chunks])
        validate_embeddings(embeddings, expected_count=len(chunks))

        vector_records = [
            EmbeddingRecord(
                id=chunk.id,
                text=chunk.text,
                embedding=list(embedding),
                metadata=chunk.metadata,
            )
            for chunk, embedding in zip(chunks, embeddings, strict=True)
        ]
        upserted = await self._vector_store.upsert(vector_records)
        if upserted < 0 or upserted > len(vector_records):
            raise AIRetrievalError(
                "Vector store returned an impossible upsert count: "
                f"{upserted} for {len(vector_records)} records."
            )
        return IndexingReport(
            received=len(records),
            upserted=upserted,
            skipped=len(records) - upserted,
        )


class KnowledgeIndexer:
    """Index approved travel-knowledge records through injected ports."""

    def __init__(self, embedder: EmbeddingProvider, vector_store: VectorStore) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    async def index(self, records: Sequence[KnowledgeRecord]) -> IndexingReport:
        approved = list(records)
        if not approved:
            return IndexingReport(received=0, upserted=0)
        identifiers = [record.id for record in approved]
        if len(set(identifiers)) != len(identifiers):
            raise AIRetrievalError("Knowledge record IDs must be unique.")
        chunks = [build_knowledge_chunk(record) for record in approved]
        embeddings = await self._embedder.embed([chunk.text for chunk in chunks])
        validate_embeddings(embeddings, expected_count=len(chunks))
        vector_records = [
            EmbeddingRecord(
                id=chunk.id,
                text=chunk.text,
                embedding=list(embedding),
                metadata=chunk.metadata,
            )
            for chunk, embedding in zip(chunks, embeddings, strict=True)
        ]
        upserted = await self._vector_store.upsert(vector_records)
        if upserted < 0 or upserted > len(vector_records):
            raise AIRetrievalError(
                "Vector store returned an impossible knowledge upsert count: "
                f"{upserted} for {len(vector_records)} records."
            )
        return IndexingReport(
            received=len(approved),
            upserted=upserted,
            skipped=len(approved) - upserted,
        )
