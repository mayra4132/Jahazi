"""Event list/detail/filter endpoint tests."""

from datetime import datetime

from app.models import Event


def add_event(
    db,
    *,
    name: str,
    category: str,
    start_at: datetime,
    end_at: datetime | None = None,
    vendor_id: str | None = None,
    attraction_id: str | None = None,
) -> Event:
    event = Event(
        name=name,
        category=category,
        description=f"{name} description",
        start_at=start_at,
        end_at=end_at,
        vendor_id=vendor_id,
        attraction_id=attraction_id,
        image_url="https://example.com/event.jpg",
        source_name="test-events",
        source_identifier=f"{name}-{start_at.isoformat()}",
        is_published=True,
    )
    db.add(event)
    db.flush()
    return event


def test_event_list_returns_stable_paginated_results(client, db):
    add_event(
        db,
        name="Late Festival",
        category="Festival",
        start_at=datetime(2026, 9, 20, 18, 0),
    )
    add_event(
        db,
        name="Early Concert",
        category="Music",
        start_at=datetime(2026, 9, 10, 19, 0),
    )
    db.commit()

    response = client.get("/api/v1/events?page=1&page_size=1")

    assert response.status_code == 200
    body = response.json()
    assert body["pagination"]["total_items"] == 2
    assert body["pagination"]["total_pages"] == 2
    assert body["data"][0]["name"] == "Early Concert"


def test_event_category_filter_is_case_insensitive_and_trimmed(client, db):
    festival = add_event(
        db,
        name="Culture Festival",
        category="Festival",
        start_at=datetime(2026, 9, 12, 9, 0),
    )
    add_event(
        db,
        name="Beach Run",
        category="Sports",
        start_at=datetime(2026, 9, 12, 7, 0),
    )
    db.commit()

    response = client.get("/api/v1/events?category=%20festival%20")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [festival.id]


def test_event_date_range_includes_overlapping_multiday_events(client, db):
    overlapping = add_event(
        db,
        name="Three Day Festival",
        category="Festival",
        start_at=datetime(2026, 9, 8, 9, 0),
        end_at=datetime(2026, 9, 10, 22, 0),
    )
    add_event(
        db,
        name="Old Event",
        category="Festival",
        start_at=datetime(2026, 9, 1, 9, 0),
        end_at=datetime(2026, 9, 2, 18, 0),
    )
    add_event(
        db,
        name="Future Event",
        category="Festival",
        start_at=datetime(2026, 9, 15, 9, 0),
    )
    db.commit()

    response = client.get("/api/v1/events?date_from=2026-09-10&date_to=2026-09-12")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [overlapping.id]


def test_event_single_day_filter_includes_events_that_start_that_day(client, db):
    event = add_event(
        db,
        name="Evening Music",
        category="Music",
        start_at=datetime(2026, 9, 12, 20, 30),
    )
    db.commit()

    response = client.get("/api/v1/events?date_from=2026-09-12&date_to=2026-09-12")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [event.id]


def test_event_search_and_relationship_filters(client, db):
    event = add_event(
        db,
        name="Stone Town Jazz",
        category="Music",
        start_at=datetime(2026, 10, 3, 19, 0),
        vendor_id="vendor-1",
        attraction_id="attraction-1",
    )
    add_event(
        db,
        name="Other Jazz",
        category="Music",
        start_at=datetime(2026, 10, 4, 19, 0),
        vendor_id="vendor-2",
    )
    db.commit()

    response = client.get(
        "/api/v1/events?search=jazz&vendor_id=vendor-1&attraction_id=attraction-1"
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [event.id]


def test_invalid_event_date_range_is_rejected(client):
    response = client.get("/api/v1/events?date_from=2026-09-20&date_to=2026-09-10")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_event_detail_returns_full_record(client, db):
    event = add_event(
        db,
        name="Sauti Festival",
        category="Festival",
        start_at=datetime(2026, 11, 1, 17, 0),
    )
    event.price_band = "premium"
    event.video_url = "https://example.com/video"
    event.source_url = "https://example.com/source"
    db.commit()

    response = client.get(f"/api/v1/events/{event.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Sauti Festival"
    assert body["category"] == "Festival"
    assert body["source_identifier"] is not None
    assert body["created_at"]


def test_missing_event_returns_shared_404(client):
    response = client.get("/api/v1/events/missing-event")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
