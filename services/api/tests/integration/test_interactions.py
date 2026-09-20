"""Interaction event API contract tests."""

from datetime import timedelta

from app.core.security import create_token
from app.models import User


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


def test_record_interaction(client, db):
    headers = auth_headers(db)

    response = client.post(
        "/api/v1/interactions",
        headers=headers,
        json={
            "event_type": "view",
            "entity_type": "attraction",
            "entity_id": "123",
            "metadata": {
                "source": "search",
            },
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["event_type"] == "view"
    assert data["entity_type"] == "attraction"
    assert data["entity_id"] == "123"
    assert data["metadata"] == {
        "source": "search",
    }


def test_record_interaction_requires_authentication(client):
    response = client.post(
        "/api/v1/interactions",
        json={
            "event_type": "search",
        },
    )

    assert response.status_code == 401