"""User interaction event API routes."""

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DatabaseSession
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.interactions import (
    InteractionEventCreate,
    InteractionEventResponse,
)
from app.services.interaction_service import InteractionService


router = APIRouter(
    prefix="/interactions",
    tags=["Interactions"],
)


@router.post(
    "",
    response_model=InteractionEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_interaction(
    request: InteractionEventCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> InteractionEventResponse:
    service = InteractionService(
        InteractionRepository(db)
    )

    interaction = service.record(
        request,
        user_id=current_user.id,
    )

    db.commit()
    db.refresh(interaction)

    return InteractionEventResponse(
        id=interaction.id,
        user_id=interaction.user_id,
        event_type=interaction.event_type,
        entity_type=interaction.entity_type,
        entity_id=interaction.entity_id,
        metadata=interaction.metadata_json,
        created_at=interaction.created_at,
)