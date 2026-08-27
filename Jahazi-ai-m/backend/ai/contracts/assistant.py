"""Grounded travel-assistant boundary contracts."""

from typing import Literal

from pydantic import Field

from .attraction import ContractModel


class ConversationMessage(ContractModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class AssistantRequest(ContractModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = None
    language: str = Field(default="en", min_length=2)
    user_context: dict[str, str] = Field(default_factory=dict)


class AssistantResponse(ContractModel):
    answer: str
    source_attraction_ids: list[str] = Field(default_factory=list)
    source_record_ids: list[str] = Field(default_factory=list)
    confidence: Literal["low", "medium", "high"] = "low"
    warnings: list[str] = Field(default_factory=list)
    status: Literal["ok", "refused", "insufficient_context", "error"] = "ok"

