"""Administrative authorization, event CRUD and correction regression tests."""

from datetime import timedelta

from app.core.security import create_token
from app.models import Attraction, User, Vendor


def add_user(db, *, email: str) -> tuple[User, dict[str, str]]:
    user = User(
        email=email,
        password_hash="test-only-hash",
        full_name="Test User",
        is_active=True,
    )
    db.add(user)
    db.commit()
    token = create_token(
        user_id=user.id,
        email=user.email,
        token_type="access",
        expires_delta=timedelta(minutes=30),
    )
    return user, {"Authorization": f"Bearer {token}"}


def add_attraction(db, *, name: str = "Old Fort", slug: str = "old-fort") -> Attraction:
    attraction = Attraction(
        name=name,
        slug=slug,
        category="Culture",
        area="Stone Town",
        is_active=True,
        source_name="admin-test",
        source_identifier=slug,
    )
    db.add(attraction)
    db.commit()
    return attraction


def add_vendor(db, *, name: str = "Island Tours", email: str = "vendor@example.com") -> Vendor:
    vendor = Vendor(
        name=name,
        email=email,
        area="Stone Town",
        application_status="approved",
    )
    db.add(vendor)
    db.commit()
    return vendor


def event_payload(**overrides):
    payload = {
        "name": "Culture Night",
        "category": "Culture",
        "description": "An evening event",
        "start_at": "2099-09-10T18:00:00",
        "end_at": "2099-09-10T21:00:00",
        "source_name": "manual-admin",
        "source_identifier": "culture-night-2099",
    }
    payload.update(overrides)
    return payload


def test_admin_routes_require_authentication_and_configured_admin(client, db):
    no_auth = client.get("/api/v1/admin/events")
    assert no_auth.status_code == 401

    _user, user_headers = add_user(db, email="traveller@example.com")
    forbidden = client.get("/api/v1/admin/events", headers=user_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"

    _admin, admin_headers = add_user(db, email="admin@example.com")
    allowed = client.get("/api/v1/admin/events", headers=admin_headers)
    assert allowed.status_code == 200


def test_admin_event_crud_publish_and_hide_control_public_visibility(client, db):
    _admin, headers = add_user(db, email="admin@example.com")

    created = client.post("/api/v1/admin/events", json=event_payload(), headers=headers)
    assert created.status_code == 201
    body = created.json()
    event_id = body["id"]
    assert body["is_published"] is False

    assert client.get(f"/api/v1/events/{event_id}").status_code == 404
    assert client.get("/api/v1/events").json()["data"] == []

    published = client.post(f"/api/v1/admin/events/{event_id}/publish", headers=headers)
    assert published.status_code == 200
    assert published.json()["is_published"] is True
    assert client.get(f"/api/v1/events/{event_id}").status_code == 200

    patched = client.patch(
        f"/api/v1/admin/events/{event_id}",
        json={"name": "Updated Culture Night"},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Updated Culture Night"

    replacement = event_payload(
        name="Replacement Event",
        source_identifier="replacement-2099",
    )
    replaced = client.put(
        f"/api/v1/admin/events/{event_id}",
        json=replacement,
        headers=headers,
    )
    assert replaced.status_code == 200
    assert replaced.json()["name"] == "Replacement Event"
    assert replaced.json()["is_published"] is True

    hidden = client.post(f"/api/v1/admin/events/{event_id}/hide", headers=headers)
    assert hidden.status_code == 200
    assert hidden.json()["is_published"] is False
    assert client.get(f"/api/v1/events/{event_id}").status_code == 404

    deleted = client.delete(f"/api/v1/admin/events/{event_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/admin/events/{event_id}", headers=headers).status_code == 404


def test_hidden_events_cannot_be_selected_or_persisted_in_itineraries(client, db):
    _admin, headers = add_user(db, email="admin@example.com")
    created = client.post("/api/v1/admin/events", json=event_payload(), headers=headers)
    event_id = created.json()["id"]

    selectable = client.get("/api/v1/itineraries/selection/events", headers=headers)
    assert selectable.status_code == 200
    assert selectable.json()["data"] == []

    save = client.post(
        "/api/v1/itineraries",
        headers=headers,
        json={
            "title": "Hidden event plan",
            "days": [
                {
                    "day_number": 1,
                    "items": [
                        {
                            "item_type": "event",
                            "title": "Hidden event",
                            "position": 1,
                            "event_id": event_id,
                        }
                    ],
                }
            ],
        },
    )
    assert save.status_code == 422
    assert save.json()["error"]["code"] == "invalid_itinerary_reference"


def test_manual_correction_routes_update_only_existing_content_fields(client, db):
    _admin, headers = add_user(db, email="admin@example.com")
    attraction = add_attraction(db)
    vendor = add_vendor(db)

    attraction_response = client.patch(
        f"/api/v1/admin/attractions/{attraction.id}/corrections",
        json={"name": "Old Fort Museum", "area": "Zanzibar City"},
        headers=headers,
    )
    assert attraction_response.status_code == 200
    assert attraction_response.json()["name"] == "Old Fort Museum"

    vendor_response = client.patch(
        f"/api/v1/admin/vendors/{vendor.id}/corrections",
        json={"name": "Island Tours Zanzibar", "email": "NEWVENDOR@example.com"},
        headers=headers,
    )
    assert vendor_response.status_code == 200
    assert vendor_response.json()["email"] == "newvendor@example.com"

    created = client.post("/api/v1/admin/events", json=event_payload(), headers=headers)
    event_id = created.json()["id"]
    event_response = client.patch(
        f"/api/v1/admin/events/{event_id}/corrections",
        json={"description": "Corrected description"},
        headers=headers,
    )
    assert event_response.status_code == 200
    assert event_response.json()["description"] == "Corrected description"


def test_event_admin_validates_dates_relationships_and_duplicate_source(client, db):
    _admin, headers = add_user(db, email="admin@example.com")
    first = client.post("/api/v1/admin/events", json=event_payload(), headers=headers)
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/admin/events",
        json=event_payload(name="Duplicate"),
        headers=headers,
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_event_source"

    invalid_relation = client.post(
        "/api/v1/admin/events",
        json=event_payload(
            source_identifier="missing-vendor",
            vendor_id="missing-vendor",
        ),
        headers=headers,
    )
    assert invalid_relation.status_code == 422
    assert invalid_relation.json()["error"]["code"] == "invalid_event_vendor"

    invalid_patch = client.patch(
        f"/api/v1/admin/events/{first.json()['id']}",
        json={"end_at": "2000-01-01T00:00:00"},
        headers=headers,
    )
    assert invalid_patch.status_code == 422
    assert invalid_patch.json()["error"]["code"] == "invalid_event_dates"

def test_admin_event_statistics_rejects_non_admin(client, db):
    _user, user_headers = add_user(db, email="statistics-traveller@example.com")

    response = client.get(
        "/api/v1/admin/events/statistics",
        headers=user_headers,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
