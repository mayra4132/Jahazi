"""AI-facing attraction and grounding contracts.

These models do not define a database schema. An integration adapter must map
the team's approved persistence model into these AI-owned contracts.
"""

from pydantic import BaseModel, ConfigDict, Field


class ContractModel(BaseModel):
    """Strict, immutable base for values crossing the AI boundary."""

    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class AIAttraction(ContractModel):
    """Minimum approved attraction information accepted by AI services."""

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    area: str = Field(min_length=1)
    description: str = Field(min_length=1)
    price_band: str | None = None
    estimated_cost_tzs: int | None = Field(default=None, ge=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    opening_info: str | None = None
    source_url: str | None = None
    source_identifier: str | None = None


class SourceReference(ContractModel):
    """Traceable reference to information supplied to an AI operation."""

    record_id: str = Field(min_length=1)
    source_identifier: str | None = None
    source_url: str | None = None


class KnowledgeRecord(ContractModel):
    """Approved non-attraction knowledge supplied by an integration owner."""

    id: str = Field(min_length=1)
    content: str = Field(min_length=1)
    topic: str | None = None
    source: SourceReference

