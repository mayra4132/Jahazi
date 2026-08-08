"""Processed-data loader tests."""

import json
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.loaders.database_loader import (
    load_processed_records,
)
from app.models import Attraction, SourceRecord


def sample_record(
    *,
    name: str = "Stone Town",
) -> dict:
    return {
        "source_name": "tourism-board",
        "source_identifier": "ATTRACTION-001",
        "name": name,
        "slug": "stone-town",
        "category": "History",
        "area": "Zanzibar City",
        "short_description": (
            "Historic centre of Zanzibar."
        ),
        "description": (
            "Stone Town is a major cultural attraction."
        ),
        "source_url": (
            "https://example.com/stone-town"
        ),
        "is_active": True,
    }


def test_new_record_is_inserted(db):
    report = load_processed_records(
        db,
        [sample_record()],
    )

    assert report.to_dict() == {
        "inserted": 1,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }

    count = db.scalar(
        select(func.count(Attraction.id))
    )

    assert count == 1


def test_unchanged_record_is_skipped(db):
    load_processed_records(
        db,
        [sample_record()],
    )

    report = load_processed_records(
        db,
        [sample_record()],
    )

    assert report.skipped == 1
    assert report.inserted == 0
    assert report.updated == 0


def test_changed_record_is_updated(db):
    load_processed_records(
        db,
        [sample_record()],
    )

    report = load_processed_records(
        db,
        [
            sample_record(
                name="Updated Stone Town"
            )
        ],
    )

    assert report.updated == 1

    attraction = db.scalar(
        select(Attraction)
    )

    assert attraction.name == (
        "Updated Stone Town"
    )


def test_missing_required_fields_fail(db):
    report = load_processed_records(
        db,
        [
            {
                "name": "Incomplete Record"
            }
        ],
    )

    assert report.failed == 1
    assert report.inserted == 0


def test_blank_required_fields_fail(db):
    record = sample_record()
    record["name"] = "   "

    report = load_processed_records(
        db,
        [record],
    )

    assert report.failed == 1
    assert report.inserted == 0


def test_source_record_is_created(db):
    load_processed_records(
        db,
        [sample_record()],
    )

    source_record = db.scalar(
        select(SourceRecord)
    )

    assert source_record is not None
    assert source_record.source_name == (
        "tourism-board"
    )
    assert source_record.source_identifier == (
        "ATTRACTION-001"
    )


def test_repeated_load_does_not_duplicate(db):
    load_processed_records(
        db,
        [sample_record()],
    )

    load_processed_records(
        db,
        [sample_record()],
    )

    attraction_count = db.scalar(
        select(func.count(Attraction.id))
    )

    source_count = db.scalar(
        select(func.count(SourceRecord.id))
    )

    assert attraction_count == 1
    assert source_count == 1


def test_complete_processed_dataset_reconciles_twice(db):
    dataset_path = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "places.json"
    )
    records = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    first_report = load_processed_records(
        db,
        records,
    )
    second_report = load_processed_records(
        db,
        records,
    )

    attraction_count = db.scalar(
        select(func.count(Attraction.id))
    )
    source_count = db.scalar(
        select(func.count(SourceRecord.id))
    )

    assert first_report.to_dict() == {
        "inserted": len(records),
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }
    assert second_report.to_dict() == {
        "inserted": 0,
        "updated": 0,
        "skipped": len(records),
        "failed": 0,
    }
    assert attraction_count == len(records)
    assert source_count == len(records)


def test_unexpected_database_failure_rolls_back(
    db,
    monkeypatch,
):
    original_commit = db.commit

    def failing_commit():
        raise OperationalError(
            "COMMIT",
            {},
            Exception("Database unavailable"),
        )

    monkeypatch.setattr(
        db,
        "commit",
        failing_commit,
    )

    with pytest.raises(OperationalError):
        load_processed_records(
            db,
            [sample_record()],
        )

    monkeypatch.setattr(
        db,
        "commit",
        original_commit,
    )

    attraction = db.scalar(
        select(Attraction)
    )

    assert attraction is None
