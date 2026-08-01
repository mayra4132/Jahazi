"""Insert or update processed attraction records."""

import json
from dataclasses import (
    asdict,
    dataclass,
)
from datetime import (
    datetime,
    timezone,
)
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Attraction,
    SourceEntityType,
    SourceRecord,
)


@dataclass
class LoadReport:
    """Result of one loader batch."""

    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    failed: int = 0

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


REQUIRED_FIELDS = {
    "source_name",
    "source_identifier",
    "name",
    "slug",
    "category",
    "area",
}


MUTABLE_FIELDS = {
    "name",
    "slug",
    "category",
    "area",
    "latitude",
    "longitude",
    "short_description",
    "description",
    "price_band",
    "opening_info",
    "image_url",
    "video_url",
    "source_url",
    "is_active",
}


def create_content_hash(
    record: dict,
) -> str:
    serialized_record = json.dumps(
        record,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )

    return sha256(
        serialized_record.encode("utf-8")
    ).hexdigest()


def upsert_attraction(
    db: Session,
    record: dict,
    report: LoadReport,
) -> None:
    """Insert, update or skip one record."""

    missing_fields = sorted(
        REQUIRED_FIELDS
        - set(record.keys())
    )

    if missing_fields:
        report.failed += 1
        return

    source_name = str(
        record["source_name"]
    ).strip()

    source_identifier = str(
        record["source_identifier"]
    ).strip()

    content_hash = (
        create_content_hash(record)
    )

    source_statement = (
        select(SourceRecord)
        .where(
            SourceRecord.entity_type
            == SourceEntityType.ATTRACTION,
            SourceRecord.source_name
            == source_name,
            SourceRecord.source_identifier
            == source_identifier,
        )
    )

    source_record = db.scalar(
        source_statement
    )

    now = (
        datetime.now(timezone.utc)
        .replace(tzinfo=None)
    )

    if (
        source_record is not None
        and source_record.content_hash
        == content_hash
    ):
        source_record.last_checked_at = now
        report.skipped += 1
        return

    attraction_statement = (
        select(Attraction)
        .where(
            Attraction.source_name
            == source_name,
            Attraction.source_identifier
            == source_identifier,
        )
    )

    attraction = db.scalar(
        attraction_statement
    )

    if attraction is None:
        attraction = Attraction(
            source_name=source_name,
            source_identifier=(
                source_identifier
            ),
        )

        db.add(attraction)
        report.inserted += 1
    else:
        report.updated += 1

    for field_name in MUTABLE_FIELDS:
        if field_name in record:
            setattr(
                attraction,
                field_name,
                record[field_name],
            )

    db.flush()

    if source_record is None:
        source_record = SourceRecord(
            entity_type=(
                SourceEntityType
                .ATTRACTION
            ),
            entity_id=attraction.id,
            source_name=source_name,
            source_identifier=(
                source_identifier
            ),
        )

        db.add(source_record)

    source_record.entity_id = (
        attraction.id
    )

    source_record.source_url = (
        record.get("source_url")
    )

    source_record.raw_data = record
    source_record.retrieved_at = now
    source_record.last_checked_at = now
    source_record.content_hash = (
        content_hash
    )