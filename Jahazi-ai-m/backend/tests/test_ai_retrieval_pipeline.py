"""Tests for AI-owned retrieval behavior at external port boundaries."""

from collections.abc import Sequence

import pytest

from ai.contracts import (
    AIAttraction,
    EmbeddingRecord,
    KnowledgeRecord,
    RetrievalQuery,
    RetrievalResult,
    SourceReference,
)
from ai.exceptions import AIRetrievalError, AIValidationError
from ai.retrieval_pipeline import (
    AttractionIndexer,
    KnowledgeIndexer,
    RetrievalService,
    build_attraction_chunk,
    build_knowledge_chunk,
)


def attraction(identifier: str = "attraction-001") -> AIAttraction:
    return AIAttraction(
        id=identifier,
        name="Old Fort",
        category="historical_site",
        area="Stone Town",
        description="An approved attraction description.",
        price_band="low",
        source_identifier="source-001",
    )


class RecordingEmbedder:
    model_name = "recording-model"

    def __init__(self, vectors: list[list[float]]) -> None:
        self.vectors = vectors
        self.received: list[str] = []

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.received = list(texts)
        return self.vectors


class RecordingVectorStore:
    def __init__(self, results: list[RetrievalResult] | None = None) -> None:
        self.records: list[EmbeddingRecord] = []
        self.results = results or []
        self.query_embedding: list[float] | None = None

    async def upsert(self, records: list[EmbeddingRecord]) -> int:
        self.records = records
        return len(records)

    async def search(self, query_embedding, limit, filters=None):
        self.query_embedding = query_embedding
        return self.results[:limit]


def test_chunk_is_deterministic_and_traceable() -> None:
    first = build_attraction_chunk(attraction())
    second = build_attraction_chunk(attraction())

    assert first == second
    assert first.id == "attraction-001"
    assert first.metadata["attraction_id"] == "attraction-001"
    assert first.metadata["source_identifier"] == "source-001"
    assert first.metadata["content_hash"] == first.content_hash
    assert "Attraction ID: attraction-001" in first.text


def test_travel_knowledge_chunk_is_deterministic_and_traceable() -> None:
    record = KnowledgeRecord(
        id="knowledge-001",
        topic="culture",
        content="Visitors should dress respectfully at religious sites.",
        source=SourceReference(
            record_id="knowledge-001",
            source_identifier="source-k-001",
            source_url="https://example.test/culture",
        ),
    )

    first = build_knowledge_chunk(record)
    second = build_knowledge_chunk(record)

    assert first == second
    assert first.metadata["record_type"] == "travel_knowledge"
    assert first.metadata["source_identifier"] == "source-k-001"
    assert "Topic: culture" in first.text


@pytest.mark.asyncio
async def test_knowledge_indexer_preserves_ids_and_metadata() -> None:
    record = KnowledgeRecord(
        id="knowledge-001",
        content="Approved ferry guidance.",
        source=SourceReference(record_id="knowledge-001"),
    )
    embedder = RecordingEmbedder([[0.2, 0.3]])
    vector_store = RecordingVectorStore()

    report = await KnowledgeIndexer(embedder, vector_store).index([record])

    assert report.received == report.upserted == 1
    assert vector_store.records[0].id == "knowledge-001"
    assert vector_store.records[0].metadata["record_id"] == "knowledge-001"


@pytest.mark.asyncio
async def test_indexer_preserves_ids_and_metadata() -> None:
    embedder = RecordingEmbedder([[0.1, 0.2, 0.3]])
    vector_store = RecordingVectorStore()

    report = await AttractionIndexer(embedder, vector_store).index([attraction()])

    assert report.received == report.upserted == 1
    assert vector_store.records[0].id == "attraction-001"
    assert vector_store.records[0].metadata["attraction_id"] == "attraction-001"


@pytest.mark.asyncio
async def test_indexer_rejects_duplicate_source_ids() -> None:
    indexer = AttractionIndexer(RecordingEmbedder([]), RecordingVectorStore())

    with pytest.raises(AIValidationError, match="Duplicate attraction IDs"):
        await indexer.index([attraction(), attraction()])


@pytest.mark.asyncio
async def test_indexer_rejects_embedding_count_mismatch() -> None:
    indexer = AttractionIndexer(RecordingEmbedder([]), RecordingVectorStore())

    with pytest.raises(AIRetrievalError, match="0 vectors for 1 texts"):
        await indexer.index([attraction()])


@pytest.mark.asyncio
async def test_search_rejects_an_unknown_attraction_id() -> None:
    result = RetrievalResult(
        attraction_id="invented-id",
        score=0.9,
        text="Unapproved result",
        metadata={"attraction_id": "invented-id"},
    )
    service = RetrievalService(
        RecordingEmbedder([[0.2, 0.4]]), RecordingVectorStore([result])
    )

    with pytest.raises(AIRetrievalError, match="unknown attraction ID"):
        await service.search(
            RetrievalQuery(text="Zanzibar history"),
            allowed_attraction_ids={"attraction-001"},
        )


@pytest.mark.asyncio
async def test_search_deduplicates_grounded_results() -> None:
    result = RetrievalResult(
        attraction_id="attraction-001",
        score=0.9,
        text="Approved result",
        metadata={"attraction_id": "attraction-001"},
    )
    service = RetrievalService(
        RecordingEmbedder([[0.2, 0.4]]), RecordingVectorStore([result, result])
    )

    results = await service.search(
        RetrievalQuery(text="Zanzibar history"),
        allowed_attraction_ids={"attraction-001"},
    )

    assert results == [result]
