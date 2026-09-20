"""Integration tests for authenticated chat sessions and messages."""

from datetime import timedelta

from app.core.security import create_token
from app.models import InteractionEvent, User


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


def test_chat_sessions_require_authentication(client):
    response = client.get("/api/v1/chat/sessions")

    assert response.status_code == 401


def test_create_and_list_chat_session(client, db):
    user, headers = add_user(
        db,
        email="chat-owner@example.com",
    )
    db.commit()

    created = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Zanzibar planning"},
        headers=headers,
    )

    assert created.status_code == 201

    body = created.json()
    assert body["user_id"] == user.id
    assert body["title"] == "Zanzibar planning"

    listed = client.get(
        "/api/v1/chat/sessions",
        headers=headers,
    )

    assert listed.status_code == 200
    sessions = listed.json()

    assert len(sessions) == 1
    assert sessions[0]["id"] == body["id"]


def test_get_chat_session_returns_messages(client, db):
    _user, headers = add_user(
        db,
        email="chat-history@example.com",
    )
    db.commit()

    created = client.post(
        "/api/v1/chat/sessions",
        json={"title": "History"},
        headers=headers,
    )

    assert created.status_code == 201
    session_id = created.json()["id"]

    response = client.get(
        f"/api/v1/chat/sessions/{session_id}",
        headers=headers,
    )

    assert response.status_code == 200

    body = response.json()
    assert body["id"] == session_id
    assert body["title"] == "History"
    assert body["messages"] == []


def test_chat_session_is_private_to_owner(client, db):
    _owner, owner_headers = add_user(
        db,
        email="chat-private-owner@example.com",
    )
    _other, other_headers = add_user(
        db,
        email="chat-private-other@example.com",
    )
    db.commit()

    created = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Private conversation"},
        headers=owner_headers,
    )

    assert created.status_code == 201
    session_id = created.json()["id"]

    response = client.get(
        f"/api/v1/chat/sessions/{session_id}",
        headers=other_headers,
    )

    assert response.status_code == 404


def test_missing_chat_session_returns_404(client, db):
    _user, headers = add_user(
        db,
        email="chat-missing@example.com",
    )
    db.commit()

    response = client.get(
        "/api/v1/chat/sessions/00000000-0000-0000-0000-000000000000",
        headers=headers,
    )

    assert response.status_code == 404


def test_chat_message_requires_existing_owned_session(client, db):
    _user, headers = add_user(
        db,
        email="chat-message-missing@example.com",
    )
    db.commit()

    response = client.post(
        "/api/v1/chat/sessions/00000000-0000-0000-0000-000000000000/messages",
        json={"content": "Hello", "limit": 5},
        headers=headers,
    )

    assert response.status_code == 404


def test_chat_message_records_interaction(client, db, monkeypatch):
    user, headers = add_user(
        db,
        email="chat-tracking@example.com",
    )
    db.commit()

    created = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Tracking"},
        headers=headers,
    )

    assert created.status_code == 201
    session_id = created.json()["id"]

    async def fake_answer_question(db, question, limit):
        return {
            "answer": "Mock response",
            "provider": "test",
            "model": "test-model",
            "success": True,
            "error_code": None,
        }

    monkeypatch.setattr(
        "app.api.routes.chat.answer_question",
        fake_answer_question,
    )

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={
            "content": "Where should I visit?",
            "limit": 5,
        },
        headers=headers,
    )

    assert response.status_code == 201

    interaction = (
        db.query(InteractionEvent)
        .filter(InteractionEvent.event_type == "chat")
        .first()
    )

    assert interaction is not None
    assert interaction.user_id == user.id
    assert interaction.entity_type == "chat_session"
    assert interaction.entity_id == session_id
    assert interaction.metadata_json == {"success": True}