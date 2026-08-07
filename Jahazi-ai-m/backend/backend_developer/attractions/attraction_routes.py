from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from .attraction_service import AttractionService
from .attraction_repository import AttractionRepository


router = APIRouter(
    prefix="/attractions",
    tags=["Attractions"],
)


def get_attraction_service(
    db: Session,
):
    repository = AttractionRepository(db)
    return AttractionService(repository)


@router.get("")
def list_attractions(
    db: Session,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=150),
    area: str | None = Query(default=None, max_length=180),
):
    """
    Return paginated attractions.

    Supports:
    - stable ordering
    - pagination metadata
    - search/filtering
    - empty list responses
    """

    service = get_attraction_service(db)

    return service.list_attractions(
        attraction_model=None,  # Lead will inject actual model
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        area=area,
    )


@router.get("/{attraction_id}")
def get_attraction(
    attraction_id: int,
    db: Session,
):
    service = get_attraction_service(db)

    try:
        return service.get_attraction_by_id(
            attraction_model=None,  # Lead will inject actual model
            attraction_id=attraction_id,
        )
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Attraction not found",
        )