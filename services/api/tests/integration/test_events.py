"""Event list/detail/filter and admin endpoint tests."""

from datetime import datetime, timedelta

from app.core.security import create_token, hash_password
from app.models import Event, User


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


def add_user(db, *, email: str, role: str) -> User:
    user = User(
        email=email,
        password_hash=hash_password("StrongPass123!"),
        full_name="Test User",
        role=role,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    return user


def auth_headers(user: User) -> dict[str, str]:
    token = create_token(
        user_id=str(user.id),
        email=user.email,
        token_type="access",
        expires_delta=timedelta(minutes=30),
    )
    return {"Authorization": f"Bearer {token}"}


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

    response = client.get(
        "/api/v1/events?date_from=2026-09-10&date_to=2026-09-12"
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [
        overlapping.id
    ]


def test_event_single_day_filter_includes_events_that_start_that_day(
    client,
    db,
):
    event = add_event(
        db,
        name="Evening Music",
        category="Music",
        start_at=datetime(2026, 9, 12, 20, 30),
    )

    db.commit()

    response = client.get(
        "/api/v1/events?date_from=2026-09-12&date_to=2026-09-12"
    )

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
        "/api/v1/events"
        "?search=jazz"
        "&vendor_id=vendor-1"
        "&attraction_id=attraction-1"
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [event.id]


def test_invalid_event_date_range_is_rejected(client):
    response = client.get(
        "/api/v1/events?date_from=2026-09-20&date_to=2026-09-10"
    )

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


# ---------------------------------------------------------------------------
# Week 7 - Admin event management tests
# ---------------------------------------------------------------------------


def test_non_admin_cannot_update_event_publication(client, db):
    user = add_user(
        db,
        email="traveller@example.com",
        role="traveller",
    )

    event = add_event(
        db,
        name="Admin Test Event",
        category="Festival",
        start_at=datetime(2026, 12, 1, 18, 0),
    )

    db.commit()

    response = client.patch(
        f"/api/v1/admin/events/{event.id}/publication",
        json={"publication_status": "unpublished"},
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_admin_can_unpublish_event_and_records_audit_fields(client, db):
    admin = add_user(
        db,
        email="admin@example.com",
        role="admin",
    )

    event = add_event(
        db,
        name="Admin Test Event",
        category="Festival",
        start_at=datetime(2026, 12, 1, 18, 0),
    )

    db.commit()

    response = client.patch(
        f"/api/v1/admin/events/{event.id}/publication",
        json={"publication_status": "unpublished"},
        headers=auth_headers(admin),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["publication_status"] == "unpublished"
    assert body["updated_by"] == admin.id
    assert body["published_at"] is None
    assert body["published_by"] is None


def test_admin_can_publish_event_and_records_publisher(client, db):
    admin = add_user(
        db,
        email="admin-publish@example.com",
        role="admin",
    )

    event = add_event(
        db,
        name="Publish Test Event",
        category="Music",
        start_at=datetime(2026, 12, 2, 18, 0),
    )

    event.publication_status = "unpublished"
    event.published_at = None
    event.published_by = None

    db.commit()

    response = client.patch(
        f"/api/v1/admin/events/{event.id}/publication",
        json={"publication_status": "published"},
        headers=auth_headers(admin),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["publication_status"] == "published"
    assert body["updated_by"] == admin.id
    assert body["published_by"] == admin.id
    assert body["published_at"] is not None


def test_admin_can_moderate_event_and_records_audit_fields(client, db):
    admin = add_user(
        db,
        email="moderator@example.com",
        role="admin",
    )

    event = add_event(
        db,
        name="Moderation Test Event",
        category="Culture",
        start_at=datetime(2026, 12, 3, 18, 0),
    )

    db.commit()

    response = client.patch(
        f"/api/v1/admin/events/{event.id}/moderation",
        json={
            "moderation_status": "rejected",
            "moderation_note": "Needs additional information.",
        },
        headers=auth_headers(admin),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["moderation_status"] == "rejected"
    assert body["moderation_note"] == "Needs additional information."
    assert body["moderated_by"] == admin.id
    assert body["updated_by"] == admin.id
    assert body["moderated_at"] is not None


def test_admin_statistics_returns_event_counts(client, db):
    admin = add_user(
        db,
        email="stats-admin@example.com",
        role="admin",
    )

    add_event(
        db,
        name="Published Event",
        category="Festival",
        start_at=datetime(2026, 12, 4, 18, 0),
    )

    unpublished = add_event(
        db,
        name="Unpublished Event",
        category="Music",
        start_at=datetime(2026, 12, 5, 18, 0),
    )
    unpublished.publication_status = "unpublished"

    pending = add_event(
        db,
        name="Pending Event",
        category="Culture",
        start_at=datetime(2026, 12, 6, 18, 0),
    )
    pending.moderation_status = "pending"

    rejected = add_event(
        db,
        name="Rejected Event",
        category="Culture",
        start_at=datetime(2026, 12, 7, 18, 0),
    )
    rejected.moderation_status = "rejected"

    db.commit()

    response = client.get(
        "/api/v1/admin/events/statistics",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_events"] == 4
    assert body["publication"]["published"] == 3
    assert body["publication"]["unpublished"] == 1
    assert body["moderation"]["approved"] == 2
    assert body["moderation"]["pending"] == 1
    assert body["moderation"]["rejected"] == 1