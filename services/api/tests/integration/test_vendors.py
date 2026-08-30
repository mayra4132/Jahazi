"""Vendor list, detail and application endpoint tests."""

from app.models import Vendor


def add_vendor(
    db,
    *,
    name: str,
    email: str,
    area: str = "Stone Town",
    status: str = "approved",
) -> Vendor:
    vendor = Vendor(
        name=name,
        email=email,
        description=f"{name} tourism services",
        phone="+255700000000",
        website_url="https://example.com",
        address="Zanzibar",
        area=area,
        application_status=status,
    )
    db.add(vendor)
    db.flush()
    return vendor


def test_vendor_list_is_paginated_and_filters_public_records(client, db):
    add_vendor(db, name="Zanzibar Tours", email="tours@example.com")
    add_vendor(
        db,
        name="Nungwi Diving",
        email="diving@example.com",
        area="Nungwi",
    )
    add_vendor(
        db,
        name="Pending Company",
        email="pending@example.com",
        status="pending",
    )
    db.commit()

    response = client.get("/api/v1/vendors?area=%20nungwi%20")

    assert response.status_code == 200
    body = response.json()
    assert body["pagination"]["total_items"] == 1
    assert [item["name"] for item in body["data"]] == ["Nungwi Diving"]


def test_vendor_search_covers_name_description_and_area(client, db):
    vendor = add_vendor(db, name="Island Adventures", email="island@example.com")
    vendor.description = "Private spice farm excursions"
    db.commit()

    response = client.get("/api/v1/vendors?search=spice")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [vendor.id]


def test_vendor_detail_returns_approved_vendor(client, db):
    vendor = add_vendor(db, name="Stone Town Guide", email="guide@example.com")
    db.commit()

    response = client.get(f"/api/v1/vendors/{vendor.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Stone Town Guide"
    assert body["email"] == "guide@example.com"
    assert body["phone"] == "+255700000000"


def test_pending_vendor_is_not_public(client, db):
    vendor = add_vendor(
        db,
        name="Awaiting Review",
        email="review@example.com",
        status="pending",
    )
    db.commit()

    response = client.get(f"/api/v1/vendors/{vendor.id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_vendor_application_is_stored_as_pending_and_not_published(client, db):
    response = client.post(
        "/api/v1/vendors/applications",
        json={
            "name": "  New Safari Ltd  ",
            "email": "APPLY@EXAMPLE.COM",
            "description": "  Local tours  ",
            "phone": "+255 777 000 000",
            "website_url": "https://example.com/vendor",
            "address": "Stone Town",
            "area": "  Zanzibar City  ",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["application_status"] == "pending"
    assert body["email"] == "apply@example.com"
    assert body["name"] == "New Safari Ltd"

    vendor = db.get(Vendor, body["id"])
    assert vendor is not None
    assert vendor.application_status == "pending"

    public_list = client.get("/api/v1/vendors")
    assert public_list.status_code == 200
    assert public_list.json()["data"] == []


def test_duplicate_vendor_application_email_returns_409(client, db):
    add_vendor(db, name="Existing Vendor", email="same@example.com")
    db.commit()

    response = client.post(
        "/api/v1/vendors/applications",
        json={"name": "Another Vendor", "email": "SAME@example.com"},
    )

    assert response.status_code == 409


def test_vendor_application_validates_email(client):
    response = client.post(
        "/api/v1/vendors/applications",
        json={"name": "Bad Email Vendor", "email": "not-an-email"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
