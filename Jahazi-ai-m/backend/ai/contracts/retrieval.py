"""Contracts for indexing and retrieval orchestration."""

from typing import Any

from pydantic import Field

from .attraction import ContractModel


class RetrievalFilters(ContractModel):
    areas: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    price_bands: list[str] = Field(default_factory=list)


class RetrievalQuery(ContractModel):
    text: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=50)
    filters: RetrievalFilters | None = None


class EmbeddingRecord(ContractModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    embedding: list[float] = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalResult(ContractModel):
    attraction_id: str = Field(min_length=1)
    score: float | None = None
    text: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class IndexingReport(ContractModel):
    received: int = Field(ge=0)
    upserted: int = Field(ge=0)
    skipped: int = Field(default=0, ge=0)
    errors: list[str] = Field(default_factory=list)

