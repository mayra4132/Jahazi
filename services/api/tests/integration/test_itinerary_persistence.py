"""Integration tests for authenticated itinerary persistence and record selection."""

from datetime import datetime, timedelta

from app.core.security import create_token
from app.models import Attraction, Event, InteractionEvent, Itinerary, User


def add_user(db, *, email: str) -> tuple[User, dict[str, str]]:
    user = User(
        email=email,
        password_hash="not-used-by-these-token-tests",
        full_name="Test Traveller",
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    token = create_token(
        user_id=user.id,
        email=user.email,
        token_type="access",
        expires_delta=timedelta(hours=1),
    )
    return user, {"Authorization": f"Bearer {token}"}


def add_attraction(
    db,
    *,
    name: str = "Stone Town",
    slug: str = "stone-town-itinerary",
    active: bool = True,
) -> Attraction:
    attraction = Attraction(
        name=name,
        slug=slug,
        category="History",
        area="Zanzibar City",
        short_description="Historic destination",
        description="Full destination description",
        price_band="low",
        source_name="test-source",
        source_identifier=slug,
        is_active=active,
    )
    db.add(attraction)
    db.flush()
    return attraction


def add_event(db, *, name: str = "Cultural Night") -> Event:
    event = Event(
        name=name,
        description="Evening cultural event",
        start_at=datetime(2026, 9, 1, 18, 0),
        end_at=datetime(2026, 9, 1, 21, 0),
        source_name="test-events",
        source_identifier=name.lower().replace(" ", "-"),
        is_published=True,
    )
    db.add(event)
    db.flush()
    return event


def itinerary_payload(attraction_id: str) -> dict:
    return {
        "title": "Zanzibar Weekend",
        "description": "Saved user itinerary",
        "start_date": "2026-09-01",
        "end_date": "2026-09-02",
        "status": "draft",
        "days": [
            {
                "day_number": 1,
                "date": "2026-09-01",
                "title": "Stone Town",
                "items": [
                    {
                        "item_type": "attraction",
                        "title": "Visit Stone Town",
                        "position": 1,
                        "attraction_id": attraction_id,
                        "start_time": "09:00:00",
                        "end_time": "11:00:00",
                    },
                    {
                        "item_type": "meal",
                        "title": "Lunch",
                        "position": 2,
                        "start_time": "12:00:00",
                    },
                ],
            }
        ],
    }


def test_itinerary_endpoints_require_access_token(client):
    response = client.get("/api/v1/itineraries")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_client_cannot_supply_user_id(client, db):
    user, headers = add_user(db, email="ownership-payload@example.com")
    attraction = add_attraction(db, slug="ownership-payload-attraction")
    db.commit()

    payload = itinerary_payload(attraction.id)
    payload["user_id"] = user.id
    response = client.post("/api/v1/itineraries", json=payload, headers=headers)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_create_and_reopen_itinerary_with_nested_records(client, db):
    user, headers = add_user(db, email="owner@example.com")
    attraction = add_attraction(db)
    db.commit()

    created = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(attraction.id),
        headers=headers,
    )

    assert created.status_code == 201
    body = created.json()
    assert body["user_id"] == user.id
    assert body["title"] == "Zanzibar Weekend"
    assert body["days"][0]["items"][0]["attraction_id"] == attraction.id
    itinerary_id = body["id"]

    reopened = client.get(f"/api/v1/itineraries/{itinerary_id}", headers=headers)
    assert reopened.status_code == 200
    assert reopened.json()["id"] == itinerary_id
    assert reopened.json()["days"][0]["items"][1]["item_type"] == "meal"


def test_create_itinerary_records_plan_interaction(client, db):
    user, headers = add_user(db, email="plan-tracking@example.com")
    attraction = add_attraction(db, slug="plan-tracking-attraction")
    db.commit()

    response = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(attraction.id),
        headers=headers,
    )

    assert response.status_code == 201

    itinerary_id = response.json()["id"]

    interaction = (
        db.query(InteractionEvent)
        .filter(InteractionEvent.event_type == "plan")
        .first()
    )

    assert interaction is not None
    assert interaction.user_id == user.id
    assert interaction.entity_type == "itinerary"
    assert interaction.entity_id == itinerary_id


def test_list_itineraries_is_paginated_and_owner_scoped(client, db):
    owner, owner_headers = add_user(db, email="owner-list@example.com")
    other, _other_headers = add_user(db, email="other-list@example.com")
    db.add_all(
        [
            Itinerary(user_id=owner.id, title="Owner A"),
            Itinerary(user_id=owner.id, title="Owner B"),
            Itinerary(user_id=other.id, title="Other User"),
        ]
    )
    db.commit()

    response = client.get(
        "/api/v1/itineraries?page=1&page_size=1",
        headers=owner_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pagination"]["total_items"] == 2
    assert body["pagination"]["total_pages"] == 2
    assert len(body["data"]) == 1
    assert body["data"][0]["title"] != "Other User"


def test_patch_edits_metadata_and_replaces_days(client, db):
    _user, headers = add_user(db, email="editor@example.com")
    attraction = add_attraction(db, slug="edit-attraction")
    db.commit()

    created = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(attraction.id),
        headers=headers,
    )
    itinerary_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/itineraries/{itinerary_id}",
        headers=headers,
        json={
            "title": "Updated Zanzibar Plan",
            "status": "active",
            "days": [
                {
                    "day_number": 1,
                    "title": "Flexible Day",
                    "items": [
                        {
                            "item_type": "custom",
                            "title": "Free exploration",
                            "position": 1,
                        }
                    ],
                }
            ],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Updated Zanzibar Plan"
    assert body["status"] == "active"
    assert len(body["days"]) == 1
    assert len(body["days"][0]["items"]) == 1
    assert body["days"][0]["items"][0]["item_type"] == "custom"


def test_put_replaces_complete_itinerary(client, db):
    _user, headers = add_user(db, email="replacer@example.com")
    attraction = add_attraction(db, slug="replace-attraction")
    db.commit()

    created = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(attraction.id),
        headers=headers,
    )
    itinerary_id = created.json()["id"]

    response = client.put(
        f"/api/v1/itineraries/{itinerary_id}",
        headers=headers,
        json={
            "title": "Replacement",
            "status": "archived",
            "days": [],
        },
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Replacement"
    assert response.json()["status"] == "archived"
    assert response.json()["days"] == []


def test_delete_itinerary_and_reopen_returns_404(client, db):
    _user, headers = add_user(db, email="deleter@example.com")
    attraction = add_attraction(db, slug="delete-attraction")
    db.commit()

    created = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(attraction.id),
        headers=headers,
    )
    itinerary_id = created.json()["id"]

    deleted = client.delete(f"/api/v1/itineraries/{itinerary_id}", headers=headers)
    assert deleted.status_code == 204
    assert deleted.content == b""

    reopened = client.get(f"/api/v1/itineraries/{itinerary_id}", headers=headers)
    assert reopened.status_code == 404
    assert reopened.json()["error"]["code"] == "itinerary_not_found"


def test_other_user_cannot_read_edit_or_delete_itinerary(client, db):
    owner, owner_headers = add_user(db, email="private-owner@example.com")
    _other, other_headers = add_user(db, email="private-other@example.com")
    itinerary = Itinerary(user_id=owner.id, title="Private itinerary")
    db.add(itinerary)
    db.commit()

    read = client.get(f"/api/v1/itineraries/{itinerary.id}", headers=other_headers)
    edit = client.patch(
        f"/api/v1/itineraries/{itinerary.id}",
        headers=other_headers,
        json={"title": "Stolen"},
    )
    delete = client.delete(f"/api/v1/itineraries/{itinerary.id}", headers=other_headers)

    assert read.status_code == 404
    assert edit.status_code == 404
    assert delete.status_code == 404

    owner_read = client.get(f"/api/v1/itineraries/{itinerary.id}", headers=owner_headers)
    assert owner_read.status_code == 200
    assert owner_read.json()["title"] == "Private itinerary"


def test_invented_or_inactive_attraction_id_is_rejected(client, db):
    _user, headers = add_user(db, email="reference-check@example.com")
    inactive = add_attraction(db, slug="inactive-reference", active=False)
    db.commit()

    invented = itinerary_payload("00000000-0000-0000-0000-000000000000")
    invented_response = client.post(
        "/api/v1/itineraries",
        json=invented,
        headers=headers,
    )
    assert invented_response.status_code == 422
    assert invented_response.json()["error"]["code"] == "invalid_itinerary_reference"

    inactive_response = client.post(
        "/api/v1/itineraries",
        json=itinerary_payload(inactive.id),
        headers=headers,
    )
    assert inactive_response.status_code == 422
    assert inactive.id in inactive_response.json()["error"]["details"]["attraction_ids"]


def test_event_reference_is_validated_and_persisted(client, db):
    _user, headers = add_user(db, email="events@example.com")
    event = add_event(db)
    db.commit()

    response = client.post(
        "/api/v1/itineraries",
        headers=headers,
        json={
            "title": "Event plan",
            "days": [
                {
                    "day_number": 1,
                    "items": [
                        {
                            "item_type": "event",
                            "title": "Cultural Night",
                            "position": 1,
                            "event_id": event.id,
                        }
                    ],
                }
            ],
        },
    )

    assert response.status_code == 201
    assert response.json()["days"][0]["items"][0]["event_id"] == event.id


def test_nested_duplicate_positions_and_wrong_reference_shape_are_rejected(client, db):
    _user, headers = add_user(db, email="shape@example.com")
    attraction = add_attraction(db, slug="shape-attraction")
    db.commit()

    payload = itinerary_payload(attraction.id)
    payload["days"][0]["items"][1]["position"] = 1
    duplicate_response = client.post("/api/v1/itineraries", headers=headers, json=payload)
    assert duplicate_response.status_code == 422
    assert duplicate_response.json()["error"]["code"] == "validation_error"

    wrong_shape = {
        "title": "Unsafe reference shape",
        "days": [
            {
                "day_number": 1,
                "items": [
                    {
                        "item_type": "custom",
                        "title": "Not allowed",
                        "position": 1,
                        "attraction_id": attraction.id,
                    }
                ],
            }
        ],
    }
    shape_response = client.post(
        "/api/v1/itineraries",
        headers=headers,
        json=wrong_shape,
    )
    assert shape_response.status_code == 422


def test_safe_selection_interfaces_return_bounded_records(client, db):
    _user, headers = add_user(db, email="picker@example.com")
    active = add_attraction(db, name="Active Beach", slug="active-picker")
    add_attraction(db, name="Hidden Beach", slug="hidden-picker", active=False)
    event = add_event(db, name="Festival Night")
    db.commit()

    attraction_response = client.get(
        "/api/v1/itineraries/selection/attractions?search=Active",
        headers=headers,
    )
    event_response = client.get(
        "/api/v1/itineraries/selection/events?search=Festival",
        headers=headers,
    )

    assert attraction_response.status_code == 200
    attraction_data = attraction_response.json()["data"]
    assert [item["id"] for item in attraction_data] == [active.id]
    assert "source_url" not in attraction_data[0]

    assert event_response.status_code == 200
    assert [item["id"] for item in event_response.json()["data"]] == [event.id]


def test_generate_preview_does_not_persist_itinerary(client, db):
    _user, headers = add_user(db, email="ai-preview@example.com")
    db.commit()

    generated = client.post(
        "/api/v1/itineraries/generate",
        json={
            "days": 1,
            "total_budget_tzs": 100000,
            "interests": ["history"],
        },
    )
    assert generated.status_code == 200

    saved = client.get("/api/v1/itineraries", headers=headers)
    assert saved.status_code == 200
    assert saved.json()["pagination"]["total_items"] == 0


def test_expired_access_token_is_rejected(client, db):
    user, _headers = add_user(db, email="expired@example.com")
    db.commit()
    expired = create_token(
        user_id=user.id,
        email=user.email,
        token_type="access",
        expires_delta=timedelta(seconds=-1),
    )

    response = client.get(
        "/api/v1/itineraries",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert response.status_code == 401


def test_itinerary_persistence_index_exists_in_model_metadata():
    index_names = {index.name for index in Itinerary.__table__.indexes}
    assert "ix_itineraries_user_updated_id" in index_names
    