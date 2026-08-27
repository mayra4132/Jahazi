"""Deterministic, grounded attraction chunk construction."""

from __future__ import annotations

from hashlib import sha256
from types import MappingProxyType
from typing import Any, Mapping

from pydantic import Field

from ai.contracts import AIAttraction, KnowledgeRecord
from ai.contracts.attraction import ContractModel


class AttractionChunk(ContractModel):
    """Text and metadata ready to be embedded by an integration provider."""

    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    metadata: dict[str, Any]


class KnowledgeChunk(ContractModel):
    """Approved travel-knowledge text and traceability metadata."""

    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    metadata: dict[str, Any]


def build_attraction_chunk(attraction: AIAttraction) -> AttractionChunk:
    """Build the same chunk for the same approved attraction fields."""

    lines = [
        f"Attraction ID: {attraction.id}",
        f"Name: {attraction.name}",
        f"Category: {attraction.category}",
        f"Area: {attraction.area}",
        f"Description: {attraction.description}",
    ]
    optional_lines = (
        ("Price band", attraction.price_band),
        ("Opening information", attraction.opening_info),
    )
    lines.extend(
        f"{label}: {value}" for label, value in optional_lines if value is not None
    )
    text = "\n".join(lines)
    content_hash = sha256(text.encode("utf-8")).hexdigest()
    metadata = {
        "attraction_id": attraction.id,
        "category": attraction.category,
        "area": attraction.area,
        "price_band": attraction.price_band or "",
        "source_identifier": attraction.source_identifier or "",
        "source_url": attraction.source_url or "",
        "content_hash": content_hash,
    }
    return AttractionChunk(
        id=attraction.id,
        text=text,
        content_hash=content_hash,
        metadata=metadata,
    )


def build_knowledge_chunk(record: KnowledgeRecord) -> KnowledgeChunk:
    """Build a deterministic chunk from an approved travel-knowledge record."""

    lines = [f"Knowledge record ID: {record.id}"]
    if record.topic:
        lines.append(f"Topic: {record.topic}")
    lines.append(f"Content: {record.content}")
    text = "\n".join(lines)
    content_hash = sha256(text.encode("utf-8")).hexdigest()
    return KnowledgeChunk(
        id=record.id,
        text=text,
        content_hash=content_hash,
        metadata={
            "record_type": "travel_knowledge",
            "record_id": record.id,
            "topic": record.topic or "",
            "source_identifier": record.source.source_identifier or "",
            "source_url": record.source.source_url or "",
            "content_hash": content_hash,
        },
    )


def chunk_metadata_view(chunk: AttractionChunk) -> Mapping[str, Any]:
    """Expose read-only metadata to prompt/evaluation code."""

    return MappingProxyType(chunk.metadata)
