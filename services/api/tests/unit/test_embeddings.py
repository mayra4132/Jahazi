import pytest

from app.ai.embeddings import (
    build_embedding_text,
    validate_place_record,
)


def make_valid_place() -> dict:
    return {
        "id": 7,
        "name": "Jozani Forest",
        "category": "Nature Attraction",
        "location": "Central South Zanzibar",
        "description": (
            "Jozani Forest is a protected forest area known for "
            "nature walks and the Zanzibar red colobus monkey."
        ),
        "estimated_cost_tzs": None,
        "budget_level": "medium",
        "interests": [
            "nature",
            "wildlife",
            "walking",
            "photography",
        ],
        "website": None,
        "source": "Jahazi local tourism dataset",
    }


def test_valid_place_record_passes_validation() -> None:
    place = make_valid_place()

    result = validate_place_record(place)

    assert result.is_valid is True
    assert result.errors == []


def test_missing_required_field_fails_validation() -> None:
    place = make_valid_place()
    del place["description"]

    result = validate_place_record(place)

    assert result.is_valid is False
    assert any(
        "description" in error
        for error in result.errors
    )


def test_null_estimated_cost_is_allowed() -> None:
    place = make_valid_place()
    place["estimated_cost_tzs"] = None

    result = validate_place_record(place)

    assert result.is_valid is True


def test_zero_estimated_cost_is_allowed() -> None:
    place = make_valid_place()
    place["estimated_cost_tzs"] = 0

    result = validate_place_record(place)

    assert result.is_valid is True


def test_negative_estimated_cost_is_rejected() -> None:
    place = make_valid_place()
    place["estimated_cost_tzs"] = -1000

    result = validate_place_record(place)

    assert result.is_valid is False


def test_embedding_text_contains_expected_fields() -> None:
    place = make_valid_place()

    text = build_embedding_text(place)

    assert "Name: Jozani Forest" in text
    assert "Category: Nature Attraction" in text
    assert "Location: Central South Zanzibar" in text
    assert "Budget level: medium" in text
    assert (
        "Interests: nature, wildlife, walking, photography"
        in text
    )


def test_invalid_record_cannot_build_embedding_text() -> None:
    place = make_valid_place()
    place["name"] = ""

    with pytest.raises(ValueError):
        build_embedding_text(place)