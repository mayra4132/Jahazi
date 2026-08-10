from sqlalchemy.orm import Session


class AttractionRepository:
    """
    Handles attraction database queries.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_attractions(
        self,
        attraction_model,
        page: int,
        page_size: int,
        search: str | None = None,
        category: str | None = None,
        area: str | None = None,
    ):
        query = self.db.query(attraction_model).filter(
            attraction_model.is_active.is_(True)
        )

        if search:
            query = query.filter(
                attraction_model.name.ilike(f"%{search}%")
            )

        if category:
            query = query.filter(
                attraction_model.category == category
            )

        if area:
            query = query.filter(
                attraction_model.area == area
            )

        total_items = query.count()

        results = (
            query
            .order_by(attraction_model.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return results, total_items


def get_attraction_by_id(
    self,
    attraction_model,
    attraction_id: int,
):
    return (
        self.db.query(attraction_model)
        .filter(
            attraction_model.id == attraction_id,
            attraction_model.is_active.is_(True)
        )
        .first()
    )