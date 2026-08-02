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