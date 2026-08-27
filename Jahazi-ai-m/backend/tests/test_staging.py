import pytest

from ai.staging import format_attraction_context, get_database_url, normalise_attraction


def sample_row() -> dict:
    return {
        "id": "3cf76c80-9120-4b4f-b8dc-f8fc44868c27",
        "name": "Old Fort",
        "slug": "old-fort",
        "category": "Historical site",
        "area": "Stone Town",
        "short_description": "A historic fort in Stone Town.",
        "description": "A historic fort used for cultural events.",
        "price_band": "low",
        "source_name": "approved staging import",
        "source_identifier": "source-20",
        "source_url": "https://example.test/old-fort",
        "is_active": True,
    }


def test_staging_record_keeps_official_source_id() -> None:
    record = normalise_attraction(sample_row())
    assert record["id"] == sample_row()["id"]
    assert record["area"] == "Stone Town"


def test_context_is_deterministic_and_grounded() -> None:
    first = format_attraction_context(sample_row())
    second = format_attraction_context(sample_row())
    assert first == second
    assert f"Attraction ID: {sample_row()['id']}" in first
    assert "Area: Stone Town" in first
    assert "Source identifier: source-20" in first
    assert "Source URL: https://example.test/old-fort" in first


def test_database_credentials_must_come_from_environment(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_database_url()
