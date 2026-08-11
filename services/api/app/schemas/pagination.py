"""Shared pagination response."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field


T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Metadata for a paginated response."""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    has_next: bool
    has_previous: bool


class PaginatedResponse(
    BaseModel,
    Generic[T],
):
    """Generic list response."""

    data: list[T]
    pagination: PaginationMeta
