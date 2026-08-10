"""Insert or update processed attraction records."""

import json
import re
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


def slugify(value: str) -> str:
    """Create a stable URL slug from an attraction name."""

    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        value.lower(),
    ).strip("-")

    return slug or "attraction"


def clean_text(
    value: object,
) -> str | None:
    """Return stripped text or None for blank values."""

    if value is None:
        return None

    cleaned = str(value).strip()

    return cleaned or None


def normalize_processed_record(
    record: dict,
) -> dict:
    """Map validated processed data to the official loader shape."""

    normalized = dict(record)

    if "source_name" not in normalized and "source" in normalized:
        normalized["source_name"] = normalized["source"]

    if (
        "source_identifier" not in normalized
        and "id" in normalized
    ):
        normalized["source_identifier"] = str(
            normalized["id"]
        )

    if "area" not in normalized and "location" in normalized:
        normalized["area"] = normalized["location"]

    if (
        "price_band" not in normalized
        and "budget_level" in normalized
    ):
        normalized["price_band"] = normalized["budget_level"]

    if "source_url" not in normalized and "website" in normalized:
        normalized["source_url"] = normalized["website"]

    if "slug" not in normalized and "name" in normalized:
        name = clean_text(normalized["name"])

        if name is not None:
            normalized["slug"] = slugify(name)

    if (
        "short_description" not in normalized
        and "description" in normalized
    ):
        description = clean_text(
            normalized["description"]
        )

        if description is not None:
            normalized["short_description"] = (
                description[:597] + "..."
                if len(description) > 600
                else description
            )

    normalized.setdefault("is_active", True)

    for field_name in REQUIRED_FIELDS:
        if field_name in normalized:
            normalized[field_name] = clean_text(
                normalized[field_name]
            )

    return normalized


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

    record = normalize_processed_record(
        record
    )

    missing_fields = sorted(
        field
        for field in REQUIRED_FIELDS
        if not record.get(field)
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
