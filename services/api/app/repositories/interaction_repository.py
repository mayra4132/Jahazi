"""Persistence operations for JAHAZI user interactions."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import InteractionEvent


class InteractionRepository:
    """Store and aggregate lightweight user interaction events."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        user_id: str | None,
        event_type: str,
        entity_type: str | None = None,
        entity_id: str | None = None,
        metadata: dict | None = None,
    ) -> InteractionEvent:
        interaction = InteractionEvent(
            user_id=user_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata_json=metadata,
        )
        self.db.add(interaction)
        self.db.flush()
        return interaction

    def count_by_type(self) -> dict[str, int]:
        rows = self.db.execute(
            select(
                InteractionEvent.event_type,
                func.count(InteractionEvent.id),
            )
            .group_by(InteractionEvent.event_type)
        ).all()

        return {
            event_type: count
            for event_type, count in rows
        }

    def count_total(self) -> int:
        return (
            self.db.scalar(
                select(func.count(InteractionEvent.id))
            )
            or 0
        )

    def count_since(self, since: datetime) -> int:
        return (
            self.db.scalar(
                select(func.count(InteractionEvent.id)).where(
                    InteractionEvent.created_at >= since
                )
            )
            or 0
        )