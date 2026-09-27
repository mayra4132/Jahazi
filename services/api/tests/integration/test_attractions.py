"""Attraction discovery, recommendation, and save API tests."""
from datetime import timedelta

from sqlalchemy import select

from app.core.security import create_token
from app.models import Attraction, Favourite, InteractionEvent, User

def auth_headers(db) -> dict[str, str]:
    user = User(
        email="traveller@example.com",
        password_hash="test-only-hash",
        is_active=True,
    )
    db.add(user)
    db.flush()

    token = create_token(
        user_id=user.id,
        email=user.email,
        token_type="access",
        expires_delta=timedelta(minutes=30),
    )
    db.commit()

    return {"Authorization": f"Bearer {token}"}


def test_attraction_recommendations(client):
    response = client.post(
        "/api/v1/attractions/recommendations",
        json={
            "interests": ["beach"],
            "limit": 3,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 3
    assert [item["name"] for item in data] == [
        "Nungwi Beach",
        "Kendwa Beach",
        "Paje Beach",
    ]

    for item in data:
        assert item["recommendation_score"] > 0
        assert item["recommendation_reasons"]


def test_attraction_recommendations_returns_empty_when_nothing_matches(client):
    response = client.post(
        "/api/v1/attractions/recommendations",
        json={
            "interests": ["nonexistent-interest"],
            "limit": 3,
        },
    )

    assert response.status_code == 200
    assert response.json() == []


def test_attraction_search_records_interaction(client, db):
    response = client.get(
        "/api/v1/attractions",
        params={"search": "beach"},
    )

    assert response.status_code == 200

    interaction = (
        db.query(InteractionEvent)
        .filter(InteractionEvent.event_type == "search")
        .first()
    )

    assert interaction is not None
    assert interaction.entity_type == "attraction"
    assert interaction.metadata_json == {
        "query": "beach",
    }


def test_attraction_view_records_interaction(client, db):
    attraction = Attraction(
        name="Test Beach",
        slug="test-beach",
        category="beach",
        area="Nungwi",
        is_active=True,
    )
    db.add(attraction)
    db.commit()
    db.refresh(attraction)

    response = client.get(
        f"/api/v1/attractions/{attraction.id}"
    )

    assert response.status_code == 200

    interaction = (
        db.query(InteractionEvent)
        .filter(InteractionEvent.event_type == "view")
        .first()
    )

    assert interaction is not None
    assert interaction.entity_type == "attraction"
    assert interaction.entity_id == attraction.id


def test_save_attraction_records_interaction(client, db):
    headers = auth_headers(db)

    attraction = Attraction(
        name="Saved Beach",
        slug="saved-beach",
        category="beach",
        area="Nungwi",
        is_active=True,
    )
    db.add(attraction)
    db.commit()
    db.refresh(attraction)

    response = client.post(
        f"/api/v1/favourites/{attraction.id}",
        headers=headers,
    )

    assert response.status_code == 201

    interaction = (
        db.query(InteractionEvent)
        .filter(InteractionEvent.event_type == "save")
        .first()
    )

    assert interaction is not None
    assert interaction.entity_type == "attraction"
    assert interaction.entity_id == attraction.id


def test_duplicate_attraction_save_returns_conflict(client, db):
    headers = auth_headers(db)

    attraction = Attraction(
        name="Duplicate Save Beach",
        slug="duplicate-save-beach",
        category="beach",
        area="Nungwi",
        is_active=True,
    )
    db.add(attraction)
    db.commit()
    db.refresh(attraction)

    first_response = client.post(
        f"/api/v1/favourites/{attraction.id}",
        headers=headers,
    )

    assert first_response.status_code == 201

    second_response = client.post(
        f"/api/v1/favourites/{attraction.id}",
        headers=headers,
    )

    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "conflict"
    assert second_response.json()["error"]["message"] == "Attraction is already saved."

def test_unsave_attraction_removes_saved_attraction(client, db):
    headers = auth_headers(db)

    attraction = Attraction(
        name="Unsave Beach",
        slug="unsave-beach",
        category="beach",
        area="Nungwi",
        is_active=True,
    )
    db.add(attraction)
    db.commit()
    db.refresh(attraction)

    save_response = client.post(
        f"/api/v1/favourites/{attraction.id}",
        headers=headers,
    )

    assert save_response.status_code == 201

    delete_response = client.delete(
        f"/api/v1/favourites/{attraction.id}",
        headers=headers,
    )

    assert delete_response.status_code == 204

    favourite = db.execute(
        select(Favourite).where(
            Favourite.attraction_id == attraction.id,
        )
    ).scalar_one_or_none()

    assert favourite is None