from backend.backend_developer.attractions.attraction_service import (
    AttractionService,
)


class FakeRepository:
    def get_attractions(
        self,
        attraction_model,
        page,
        page_size,
        search=None,
        category=None,
        area=None,
    ):
        return [], 0


def test_empty_attractions_returns_empty_list():
    service = AttractionService(FakeRepository())

    result = service.list_attractions(
        attraction_model=None,
        page=1,
        page_size=20,
    )

    assert result["data"] == []
    assert result["pagination"]["total_items"] == 0
    assert result["pagination"]["total_pages"] == 0
    assert result["pagination"]["has_next"] is False
    assert result["pagination"]["has_previous"] is False


def test_attractions_pagination_metadata():
    class Repository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            return ["attraction1", "attraction2"], 25

    service = AttractionService(Repository())

    result = service.list_attractions(
        attraction_model=None,
        page=1,
        page_size=10,
    )

    assert result["pagination"]["total_items"] == 25
    assert result["pagination"]["total_pages"] == 3
    assert result["pagination"]["has_next"] is True
    assert result["pagination"]["has_previous"] is False


def test_default_pagination_values():
    class Repository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            return [], 0

    service = AttractionService(Repository())

    result = service.list_attractions(
        attraction_model=None
    )

    assert result["pagination"]["page"] == 1
    assert result["pagination"]["page_size"] == 20


def test_invalid_page_is_rejected():
    class Repository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            return [], 0

    service = AttractionService(Repository())

    try:
        service.list_attractions(
            attraction_model=None,
            page=0,
            page_size=20,
        )
    except Exception:
        assert True
    else:
        assert False


def test_database_failure_is_handled():
    class FailingRepository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            raise Exception("Database unavailable")

    service = AttractionService(FailingRepository())

    try:
        service.list_attractions(
            attraction_model=None
        )
    except Exception as error:
        assert str(error) == "Database unavailable"


def test_get_attraction_by_id_returns_attraction():
    class Repository:
        def get_attraction_by_id(
            self,
            attraction_model,
            attraction_id,
        ):
            return {
                "id": attraction_id,
                "name": "Stone Town",
            }

    service = AttractionService(Repository())

    result = service.get_attraction_by_id(
        attraction_model=None,
        attraction_id=1,
    )

    assert result["id"] == 1
    assert result["name"] == "Stone Town"


def test_get_attraction_by_id_not_found():
    class Repository:
        def get_attraction_by_id(
            self,
            attraction_model,
            attraction_id,
        ):
            return None

    service = AttractionService(Repository())

    try:
        service.get_attraction_by_id(
            attraction_model=None,
            attraction_id=999,
        )
    except ValueError as error:
        assert str(error) == "Attraction not found"
    else:
        assert False


def test_category_filter_is_passed_to_repository():
    captured = {}

    class Repository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            captured["category"] = category
            return [], 0

    service = AttractionService(Repository())

    service.list_attractions(
        attraction_model=None,
        category="Beach",
    )

    assert captured["category"] == "Beach"


def test_area_filter_is_passed_to_repository():
    captured = {}

    class Repository:
        def get_attractions(
            self,
            attraction_model,
            page,
            page_size,
            search=None,
            category=None,
            area=None,
        ):
            captured["area"] = area
            return [], 0

    service = AttractionService(Repository())

    service.list_attractions(
        attraction_model=None,
        area="Stone Town",
    )

    assert captured["area"] == "Stone Town"