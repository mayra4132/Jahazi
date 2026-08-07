from math import ceil


class AttractionService:
    """
    Handles attraction business logic.
    """

    def __init__(self, repository):
        self.repository = repository

    def list_attractions(
        self,
        attraction_model,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        category: str | None = None,
        area: str | None = None,
    ):
        if page < 1:
           raise ValueError("Page must be greater than or equal to 1")

        if page_size < 1:
           raise ValueError("Page size must be greater than or equal to 1") 

        attractions, total_items = self.repository.get_attractions(
            attraction_model=attraction_model,
            page=page,
            page_size=page_size,
            search=search,
            category=category,
            area=area,
        )

        total_pages = (
            ceil(total_items / page_size)
            if total_items > 0
            else 0
        )

        return {
            "data": attractions,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_items": total_items,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1,
            },
        }
    def get_attraction_by_id(
        self,
        attraction_model,
        attraction_id: int,
    ):
        attraction = self.repository.get_attraction_by_id(
            attraction_model=attraction_model,
            attraction_id=attraction_id,
        )

        if attraction is None:
            raise ValueError("Attraction not found")

        return attraction