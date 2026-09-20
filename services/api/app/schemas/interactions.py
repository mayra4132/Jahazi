"""Schemas for JAHAZI user interaction tracking."""

from typing import Any, Literal

from pydantic import BaseModel, Field


InteractionType = Literal[
    "search",
    "view",
    "save",
    "plan",
    "chat",
]


class InteractionEventCreate(BaseModel):
    event_type: InteractionType
    entity_type: str | None = Field(default=None, max_length=30)
    entity_id: str | None = Field(default=None, max_length=36)
    metadata: dict[str, Any] | None = None


class InteractionEventResponse(BaseModel):
    id: str
    user_id: str | None
    event_type: InteractionType
    entity_type: str | None
    entity_id: str | None
    metadata: dict[str, Any] | None
    created_at: Any

    model_config = {"from_attributes": True}


class InteractionStatistics(BaseModel):
    search: int = Field(ge=0)
    view: int = Field(ge=0)
    save: int = Field(ge=0)
    plan: int = Field(ge=0)
    chat: int = Field(ge=0)


class InteractionSummary(BaseModel):
    total: int = Field(ge=0)
    events: InteractionStatistics