
"""Schemas for the JAHAZI AI assistant."""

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


class ChatSessionCreate(BaseModel):
    title: str | None = Field(default=None, max_length=250)


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=5, ge=1, le=10)


class ChatMessageResponse(BaseModel):
    id: str
    role: str
    content: str
    provider: str | None = None
    model: str | None = None
    success: bool
    error_code: str | None = None
    created_at: Any

    model_config = {"from_attributes": True}


class ChatSessionResponse(BaseModel):
    id: str
    user_id: str
    title: str | None = None
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}


class ChatSessionDetailResponse(ChatSessionResponse):
    messages: list[ChatMessageResponse] = Field(default_factory=list)
