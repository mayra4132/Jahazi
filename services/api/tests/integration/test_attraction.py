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


def test_price_band_filter_is_case_insensitive(client, db):
    add_attraction(db, name="Budget Beach", slug="budget-beach")
    premium = add_attraction(db, name="Premium Cruise", slug="premium-cruise")
    premium.price_band = "premium"
    db.commit()

    response = client.get("/api/v1/attractions?price_band=PREMIUM")

    assert response.status_code == 200
    body = response.json()
    assert body["pagination"]["total_items"] == 1
    assert body["data"][0]["slug"] == "premium-cruise"


def test_search_covers_description_category_and_area(client, db):
    beach = add_attraction(db, name="Hidden Gem", slug="hidden-gem")
    beach.description = "A quiet place for sunset photography."
    add_attraction(
        db,
        name="Old Fort",
        slug="old-fort",
        category="History",
        area="Stone Town",
    )
    db.commit()

    by_description = client.get("/api/v1/attractions?search=photography")
    by_category = client.get("/api/v1/attractions?search=history")
    by_area = client.get("/api/v1/attractions?search=stone%20town")

    assert [item["slug"] for item in by_description.json()["data"]] == ["hidden-gem"]
    assert [item["slug"] for item in by_category.json()["data"]] == ["old-fort"]
    assert [item["slug"] for item in by_area.json()["data"]] == ["old-fort"]


def test_search_treats_like_wildcards_as_literal_text(client, db):
    add_attraction(db, name="Normal Beach", slug="normal-beach")
    db.commit()

    response = client.get("/api/v1/attractions?search=%25")

    assert response.status_code == 200
    assert response.json()["data"] == []


def test_category_and_area_filters_are_case_insensitive_and_trimmed(client, db):
    add_attraction(
        db,
        name="Nungwi Beach",
        slug="nungwi-beach-case",
        category="Beach",
        area="Nungwi",
    )
    db.commit()

    response = client.get(
        "/api/v1/attractions?category=%20beach%20&area=%20NUNGWI%20"
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1


def test_map_bounding_box_filters_and_returns_coordinates(client, db):
    inside = add_attraction(db, name="Stone Town", slug="stone-town-map")
    inside.latitude = -6.1622
    inside.longitude = 39.1921

    outside = add_attraction(db, name="Nungwi", slug="nungwi-map")
    outside.latitude = -5.7265
    outside.longitude = 39.2987
    db.commit()

    response = client.get(
        "/api/v1/attractions"
        "?min_latitude=-6.30&max_latitude=-6.00"
        "&min_longitude=39.10&max_longitude=39.25"
    )

    assert response.status_code == 200
    body = response.json()
    assert [item["slug"] for item in body["data"]] == ["stone-town-map"]
    assert float(body["data"][0]["latitude"]) == -6.1622
    assert float(body["data"][0]["longitude"]) == 39.1921


def test_has_coordinates_filter(client, db):
    mapped = add_attraction(db, name="Mapped", slug="mapped")
    mapped.latitude = -6.1
    mapped.longitude = 39.2
    add_attraction(db, name="Unmapped", slug="unmapped")
    db.commit()

    response = client.get("/api/v1/attractions?has_coordinates=true")

    assert response.status_code == 200
    assert [item["slug"] for item in response.json()["data"]] == ["mapped"]


def test_invalid_coordinate_bounds_are_rejected(client):
    response = client.get(
        "/api/v1/attractions?min_latitude=5&max_latitude=-5"
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_out_of_range_coordinates_are_rejected(client):
    response = client.get("/api/v1/attractions?min_latitude=-91")

    assert response.status_code == 422


def test_detail_returns_full_fields_and_supports_slug(client, db):
    attraction = add_attraction(
        db,
        name="Forodhani Gardens",
        slug="forodhani-gardens",
        category="Food",
        area="Stone Town",
    )
    attraction.latitude = -6.1616
    attraction.longitude = 39.1905
    attraction.opening_info = "Open daily"
    attraction.video_url = "https://example.com/video"
    attraction.source_url = "https://example.com/source"
    db.commit()

    response = client.get("/api/v1/attractions/forodhani-gardens")

    assert response.status_code == 200
    body = response.json()
    expected_fields = {
        "id",
        "vendor_id",
        "name",
        "slug",
        "category",
        "area",
        "short_description",
        "description",
        "price_band",
        "opening_info",
        "image_url",
        "video_url",
        "latitude",
        "longitude",
        "source_url",
        "source_name",
        "source_identifier",
        "is_active",
        "created_at",
        "updated_at",
    }
    assert expected_fields <= body.keys()
    assert body["slug"] == "forodhani-gardens"


def test_discovery_list_executes_bounded_query_count(client, db):
    from sqlalchemy import event
    from app.db.session import engine

    for number in range(150):
        attraction = add_attraction(
            db,
            name=f"Beach {number:03d}",
            slug=f"performance-beach-{number}",
            category="Beach",
            area="Nungwi",
        )
        attraction.price_band = "mid"
        attraction.latitude = -5.8
        attraction.longitude = 39.3
    db.commit()

    statements = []

    def capture_statement(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture_statement)
    try:
        response = client.get(
            "/api/v1/attractions?page=3&page_size=25"
            "&category=beach&area=nungwi&price_band=mid"
            "&has_coordinates=true"
        )
    finally:
        event.remove(engine, "before_cursor_execute", capture_statement)

    assert response.status_code == 200
    assert len(response.json()["data"]) == 25
    assert response.json()["pagination"]["total_items"] == 150
    # One COUNT query plus one bounded page query; no N+1 queries.
    assert len(statements) == 2
    assert "LIMIT" in statements[1].upper()


def test_discovery_indexes_exist_in_model_metadata():
    from app.models import Attraction

    index_names = {index.name for index in Attraction.__table__.indexes}

    assert "ix_attractions_active_category_area_name" in index_names
    assert "ix_attractions_active_price_band" in index_names
    assert "ix_attractions_active_coordinates" in index_names
