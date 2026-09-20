"""Administrative summary-statistics contract tests."""

from datetime import datetime, timedelta

from app.core.security import create_token
from app.models import Attraction, Event, InteractionEvent, Itinerary, User, Vendor

def admin_headers(db) -> dict[str, str]:
    admin = User(
        email="admin@example.com",
        password_hash="test-only-hash",
        is_active=True,
    )
    db.add(admin)
    db.flush()
    token = create_token(
        user_id=admin.id,
        email=admin.email,
        token_type="access",
        expires_delta=timedelta(minutes=30),
    )
    db.commit()
    return {"Authorization": f"Bearer {token}"}


def test_summary_statistics_has_stable_count_only_contract(client, db):
    headers = admin_headers(db)
    db.add_all(
        [
            Attraction(
                name="Active Attraction",
                slug="active-attraction",
                category="Nature",
                area="North",
                is_active=True,
            ),
            Attraction(
                name="Hidden Attraction",
                slug="hidden-attraction",
                category="Nature",
                area="South",
                is_active=False,
            ),
            Event(
                name="Published Future",
                category="Festival",
                start_at=datetime(2099, 1, 1, 12, 0),
                is_published=True,
            ),
            Event(
                name="Hidden Future",
                category="Festival",
                start_at=datetime(2099, 1, 2, 12, 0),
                is_published=False,
            ),
            Vendor(name="Approved", application_status="approved"),
            Vendor(name="Pending", application_status="pending"),
            Vendor(name="Rejected", application_status="rejected"),
        ]
    )
    db.flush()
    admin = db.query(User).filter_by(email="admin@example.com").one()
    db.add(Itinerary(user_id=admin.id, title="Plan"))
    db.commit()

    response = client.get("/api/v1/analytics/summary", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "attractions": {"total": 2, "active": 1, "hidden": 1},
        "events": {"total": 2, "published": 1, "hidden": 1, "upcoming_published": 1},
        "vendors": {"total": 3, "approved": 1, "pending": 1, "rejected": 1},
        "users": {"total": 1, "active": 1},
        "itineraries": {"total": 1},
    }


def test_summary_statistics_rejects_non_admin(client, db):
    user = User(email="traveller@example.com", password_hash="test", is_active=True)
    db.add(user)
    db.commit()
    token = create_token(
        user_id=user.id,
        email=user.email,
        token_type="access",
        expires_delta=timedelta(minutes=30),
    )
    response = client.get(
        "/api/v1/analytics/summary",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_interaction_statistics_returns_event_counts(client, db):
    headers = admin_headers(db)

    db.add_all(
        [
            InteractionEvent(event_type="search"),
            InteractionEvent(event_type="search"),
            InteractionEvent(event_type="view"),
            InteractionEvent(event_type="save"),
            InteractionEvent(event_type="plan"),
            InteractionEvent(event_type="chat"),
        ]
    )
    db.commit()

    response = client.get(
        "/api/v1/analytics/interactions",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json() == {
        "total": 6,
        "events": {
            "search": 2,
            "view": 1,
            "save": 1,
            "plan": 1,
            "chat": 1,
        },
    }


def test_interaction_statistics_rejects_non_admin(client, db):
    user = User(
        email="traveller@example.com",
        password_hash="test",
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

    response = client.get(
        "/api/v1/analytics/interactions",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403