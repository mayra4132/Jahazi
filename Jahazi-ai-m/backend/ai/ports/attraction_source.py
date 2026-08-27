"""Port owned by AI and implemented by the backend/data integration owner."""

from typing import Protocol

from ai.contracts import AIAttraction


class AttractionSource(Protocol):
    """Supply approved active attractions; AI does not own persistence."""

    async def list_active_attractions(self, limit: int) -> list[AIAttraction]: ...

