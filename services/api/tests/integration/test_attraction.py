"""Attraction list and detail endpoint tests."""

from app.models import Attraction


def add_attraction(
    db,
    *,
    name: str,
    slug: str,
    category: str = "Beach",
    area: str = "Nungwi",
    active: bool = True,
) -> Attraction:
    attraction = Attraction(
        name=name,
        slug=slug,
        category=category,
        area=area,
        short_description=(
            f"{name} short description"
        ),
        description=f"{name} full description",
        image_url="https://example.com/image.jpg",
        price_band="mid",
        source_name="tourism-board",
        source_identifier=slug,
        is_active=active,
    )

    db.add(attraction)
    db.flush()

    return attraction


def test_empty_results_are_explicit(client):
    response = client.get(
        "/api/v1/attractions"
    )

    assert response.status_code == 200

    assert response.json() == {
        "data": [],
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total_items": 0,
            "total_pages": 0,
            "has_next": False,
            "has_previous": False,
        },
    }


def test_default_pagination(client, db):
    add_attraction(
        db,
        name="Stone Town",
        slug="stone-town",
    )
    db.commit()

    response = client.get(
        "/api/v1/attractions"
    )

    assert response.status_code == 200

    pagination = response.json()["pagination"]

    assert pagination["page"] == 1
    assert pagination["page_size"] == 20
    assert pagination["total_items"] == 1


def test_invalid_page_is_rejected(client):
    response = client.get(
        "/api/v1/attractions?page=0"
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == (
        "validation_error"
    )


def test_invalid_page_size_is_rejected(client):
    response = client.get(
        "/api/v1/attractions?page_size=101"
    )

    assert response.status_code == 422


def test_stable_ordering_by_name_and_id(
    client,
    db,
):
    add_attraction(
        db,
        name="Zanzibar Zoo",
        slug="zanzibar-zoo",
    )
    add_attraction(
        db,
        name="Alpha Beach",
        slug="alpha-beach",
    )
    add_attraction(
        db,
        name="Alpha Beach",
        slug="alpha-beach-two",
    )

    db.commit()

    response = client.get(
        "/api/v1/attractions"
    )

    names = [
        item["name"]
        for item in response.json()["data"]
    ]

    assert names == [
        "Alpha Beach",
        "Alpha Beach",
        "Zanzibar Zoo",
    ]


def test_pagination_metadata(client, db):
    for number in range(5):
        add_attraction(
            db,
            name=f"Attraction {number}",
            slug=f"attraction-{number}",
        )

    db.commit()

    response = client.get(
        "/api/v1/attractions?page=2&page_size=2"
    )

    assert response.status_code == 200

    assert response.json()["pagination"] == {
        "page": 2,
        "page_size": 2,
        "total_items": 5,
        "total_pages": 3,
        "has_next": True,
        "has_previous": True,
    }


def test_search_filter(client, db):
    add_attraction(
        db,
        name="Nungwi Beach",
        slug="nungwi-beach",
    )
    add_attraction(
        db,
        name="Stone Town",
        slug="stone-town",
        category="History",
        area="Zanzibar City",
    )

    db.commit()

    response = client.get(
        "/api/v1/attractions?search=Nungwi"
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["name"] == (
        "Nungwi Beach"
    )


def test_category_and_area_filters(
    client,
    db,
):
    add_attraction(
        db,
        name="Nungwi Beach",
        slug="nungwi-beach",
        category="Beach",
        area="Nungwi",
    )
    add_attraction(
        db,
        name="Stone Town",
        slug="stone-town",
        category="History",
        area="Zanzibar City",
    )

    db.commit()

    response = client.get(
        (
            "/api/v1/attractions"
            "?category=Beach&area=Nungwi"
        )
    )

    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["slug"] == (
        "nungwi-beach"
    )


def test_inactive_attractions_are_excluded(
    client,
    db,
):
    add_attraction(
        db,
        name="Visible Beach",
        slug="visible-beach",
        active=True,
    )
    add_attraction(
        db,
        name="Hidden Beach",
        slug="hidden-beach",
        active=False,
    )

    db.commit()

    response = client.get(
        "/api/v1/attractions"
    )

    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["name"] == (
        "Visible Beach"
    )


def test_attraction_detail_succeeds(
    client,
    db,
):
    attraction = add_attraction(
        db,
        name="Stone Town",
        slug="stone-town",
        category="History",
        area="Zanzibar City",
    )

    db.commit()

    response = client.get(
        f"/api/v1/attractions/{attraction.id}"
    )

    assert response.status_code == 200
    assert response.json()["slug"] == "stone-town"
    assert response.json()["source_identifier"] == (
        "stone-town"
    )


def test_missing_attraction_returns_shared_404(
    client,
):
    response = client.get(
        "/api/v1/attractions/missing-id"
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == (
        "not_found"
    )


def test_attraction_list_database_failure_returns_503(client, monkeypatch):
    """A repository/database failure must use the shared 503 contract."""
    from sqlalchemy.exc import OperationalError
    from app.repositories.attraction_repository import AttractionRepository

    def fail_list(*args, **kwargs):
        raise OperationalError(
            "SELECT 1",
            {},
            RuntimeError("database unavailable"),
        )

    monkeypatch.setattr(AttractionRepository, "list_active", fail_list)

    response = client.get("/api/v1/attractions")

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "database_unavailable"
    assert body["error"]["message"] == "The database operation failed."
    assert body["error"]["request_id"]
