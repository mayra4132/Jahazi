"""Verify repeatable M1 processed-data loading."""

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import func, select


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import SessionLocal
from app.loaders.database_loader import (
    load_processed_records,
)
from app.models import (
    Attraction,
    SourceEntityType,
    SourceRecord,
)


def count_attractions(db) -> int:
    return (
        db.scalar(
            select(func.count(Attraction.id))
        )
        or 0
    )


def count_attraction_sources(db) -> int:
    return (
        db.scalar(
            select(func.count(SourceRecord.id)).where(
                SourceRecord.entity_type
                == SourceEntityType.ATTRACTION
            )
        )
        or 0
    )


def read_records(path: Path) -> list[dict]:
    payload = json.loads(
        path.read_text(encoding="utf-8")
    )

    if not isinstance(payload, list):
        raise ValueError(
            "Input JSON must be a list of records."
        )

    return payload


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Load the processed attraction batch twice "
            "and reconcile database counts."
        )
    )
    parser.add_argument(
        "path",
        help="Path to the processed attraction JSON list.",
    )

    arguments = parser.parse_args()
    records = read_records(Path(arguments.path))

    with SessionLocal() as db:
        before_attractions = count_attractions(db)
        before_sources = count_attraction_sources(db)

        first_report = load_processed_records(
            db,
            records,
        )
        after_first_attractions = count_attractions(db)
        after_first_sources = count_attraction_sources(db)

        second_report = load_processed_records(
            db,
            records,
        )
        after_second_attractions = count_attractions(db)
        after_second_sources = count_attraction_sources(db)

    result = {
        "input_records": len(records),
        "before": {
            "attractions": before_attractions,
            "attraction_sources": before_sources,
        },
        "first_load": first_report.to_dict(),
        "after_first": {
            "attractions": after_first_attractions,
            "attraction_sources": after_first_sources,
        },
        "second_load": second_report.to_dict(),
        "after_second": {
            "attractions": after_second_attractions,
            "attraction_sources": after_second_sources,
        },
    }

    expected_after_first = (
        before_attractions
        + first_report.inserted
    )
    expected_after_second = (
        after_first_attractions
        + second_report.inserted
    )

    if after_first_attractions != expected_after_first:
        raise RuntimeError(
            "First load count reconciliation failed."
        )

    if after_second_attractions != expected_after_second:
        raise RuntimeError(
            "Second load count reconciliation failed."
        )

    if second_report.inserted != 0:
        raise RuntimeError(
            "Second load inserted duplicate records."
        )

    print(json.dumps(result, indent=2, sort_keys=True))
    print("PASS: M1 processed batch load reconciled.")


if __name__ == "__main__":
    main()
