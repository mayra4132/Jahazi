"""Business logic for JAHAZI user interaction tracking."""

from app.repositories.interaction_repository import InteractionRepository
from app.schemas.interactions import (
    InteractionEventCreate,
    InteractionSummary,
)


class InteractionService:
    """Validate and record user interaction events."""

    def __init__(self, repository: InteractionRepository):
        self.repository = repository

    def record(
        self,
        request: InteractionEventCreate,
        *,
        user_id: str | None,
    ):
        return self.repository.create(
            user_id=user_id,
            event_type=request.event_type,
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            metadata=request.metadata,
        )

    def summary(self) -> InteractionSummary:
        """Return aggregate interaction counts."""

        counts = self.repository.count_by_type()

        events = {
            "search": counts.get("search", 0),
            "view": counts.get("view", 0),
            "save": counts.get("save", 0),
            "plan": counts.get("plan", 0),
            "chat": counts.get("chat", 0),
        }

        return InteractionSummary(
            total=self.repository.count_total(),
            events=events,
        )