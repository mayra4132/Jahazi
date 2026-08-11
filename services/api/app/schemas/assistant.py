"""Schemas for the JAHAZI assistant endpoint."""
from typing import Any
from pydantic import BaseModel, Field


class AssistantRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=5, ge=1, le=10)


class AssistantResponse(BaseModel):
    answer: str
    provider: str
    model: str
    success: bool
    sources: list[dict[str, Any]] = Field(default_factory=list)
    error_code: str | None = None
