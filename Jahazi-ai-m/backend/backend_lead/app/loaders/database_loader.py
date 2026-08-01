"""Load processed records in one transaction."""

import json
from pathlib import Path

from sqlalchemy.exc import (
    SQLAlchemyError,
)
from sqlalchemy.orm import Session

from app.loaders.upsert import (
    LoadReport,
    upsert_attraction,
)


def load_processed_records(
    db: Session,
    records: list[dict],
) -> LoadReport:
    """Load all records and commit once."""

    report = LoadReport()

    try:
        for record in records:
            try:
                upsert_attraction(
                    db,
                    record,
                    report,
                )
            except (
                TypeError,
                ValueError,
                KeyError,
            ):
                report.failed += 1

        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise

    return report


def load_json_file(
    db: Session,
    path: str | Path,
) -> LoadReport:
    """Read a JSON list and load it."""

    file_path = Path(path)

    payload = json.loads(
        file_path.read_text(
            encoding="utf-8"
        )
    )

    if not isinstance(payload, list):
        raise ValueError(
            "Input JSON must be a list "
            "of records."
        )

    return load_processed_records(
        db,
        payload,
    )