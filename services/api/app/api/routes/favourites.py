"""Saved attraction API routes."""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import CurrentUser, DatabaseSession
from app.repositories.attraction_repository import AttractionRepository
from app.repositories.favourite_repository import FavouriteRepository
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.interactions import InteractionEventCreate
from app.services.interaction_service import InteractionService


router = APIRouter(
    prefix="/favourites",
    tags=["Favourites"],
)


@router.post(
    "/{attraction_id}",
    status_code=status.HTTP_201_CREATED,
    summary="Save an attraction",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Attraction not found"},
        409: {"description": "Attraction already saved"},
    },
)
def save_attraction(
    attraction_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    """Save an attraction for the authenticated user."""

    attraction = AttractionRepository(db).get_active(attraction_id)

    if attraction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attraction not found.",
        )

    repository = FavouriteRepository(db)

    if repository.get(
        user_id=current_user.id,
        attraction_id=attraction.id,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Attraction is already saved.",
        )

    favourite = repository.create(
        user_id=current_user.id,
        attraction_id=attraction.id,
    )

    InteractionService(
        InteractionRepository(db)
    ).record(
        InteractionEventCreate(
            event_type="save",
            entity_type="attraction",
            entity_id=attraction.id,
        ),
        user_id=current_user.id,
    )

    db.commit()
    db.refresh(favourite)

    return {
        "id": favourite.id,
        "attraction_id": favourite.attraction_id,
        "created_at": favourite.created_at,
    }


@router.delete(
    "/{attraction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unsave an attraction",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Saved attraction not found"},
    },
)
def unsave_attraction(
    attraction_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    """Remove an attraction from the authenticated user's saved attractions."""

    repository = FavouriteRepository(db)

    favourite = repository.get(
        user_id=current_user.id,
        attraction_id=attraction_id,
    )

    if favourite is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved attraction not found.",
        )

    repository.delete(favourite)
    db.commit()

    return None