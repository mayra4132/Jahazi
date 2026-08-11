"""Shared API response and error contracts."""

from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """One validation or business-rule error."""

    field: str | None = None
    message: str


class ErrorBody(BaseModel):
    """Standard API error body."""

    code: str
    message: str
    details: Any | None = None
    request_id: str


class ErrorResponse(BaseModel):
    """Standard API error response."""

    error: ErrorBody


class MessageResponse(BaseModel):
    """Simple message response."""

    message: str = Field(examples=["Operation completed successfully."])