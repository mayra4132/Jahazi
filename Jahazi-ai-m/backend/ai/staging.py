"""Read and format approved attraction records for the AI layer."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

ATTRACTION_SELECT = """
SELECT id, name, slug, category, area, short_description, description,
       price_band, latitude, longitude, opening_info, image_url, video_url,
       source_url, source_name, source_identifier, is_active
FROM attractions
WHERE is_active = true
ORDER BY id
LIMIT :limit
"""


def get_database_url(database_url: str | None = None) -> str:
    """Return a database URL without embedding credentials in source code."""
    value = (database_url or os.getenv("DATABASE_URL", "")).strip()
    if not value:
        raise RuntimeError("DATABASE_URL is required to read staging records.")
    return value


def fetch_staging_attractions(
    limit: int = 25, database_url: str | None = None
) -> list[dict[str, Any]]:
    """Read a deterministic sample of active attractions from PostgreSQL."""
    if limit < 1:
        raise ValueError("Attraction sample limit must be at least 1.")
    from sqlalchemy import create_engine, text

    engine = create_engine(get_database_url(database_url), pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                text(ATTRACTION_SELECT), {"limit": limit}
            ).mappings()
            return [normalise_attraction(row) for row in rows]
    finally:
        engine.dispose()


def normalise_attraction(row: Mapping[str, Any]) -> dict[str, Any]:
    """Convert an official database row to the stable AI record contract."""
    description = row.get("description") or row.get("short_description")
    record = {
        "id": str(row.get("id", "")).strip(),
        "name": str(row.get("name", "")).strip(),
        "slug": _optional_text(row.get("slug")),
        "category": str(row.get("category", "")).strip(),
        "area": str(row.get("area", "")).strip(),
        "short_description": _optional_text(row.get("short_description")),
        "description": _optional_text(description),
        "price_band": _optional_text(row.get("price_band")),
        "latitude": _optional_number(row.get("latitude")),
        "longitude": _optional_number(row.get("longitude")),
        "opening_info": _optional_text(row.get("opening_info")),
        "image_url": _optional_text(row.get("image_url")),
        "video_url": _optional_text(row.get("video_url")),
        "source_url": _optional_text(row.get("source_url")),
        "source_name": _optional_text(row.get("source_name")),
        "source_identifier": _optional_text(row.get("source_identifier")),
        "is_active": bool(row.get("is_active", True)),
    }
    missing = [
        field for field in ("id", "name", "category", "area", "description")
        if not record[field]
    ]
    if missing:
        raise ValueError(
            "Staging attraction is missing AI-required fields: "
            + ", ".join(missing)
        )
    return record


def format_attraction_context(attraction: Mapping[str, Any]) -> str:
    """Create deterministic, human-readable context for retrieval/prompts."""
    record = normalise_attraction(attraction)
    lines = [
        f"Attraction ID: {record['id']}", f"Name: {record['name']}",
        f"Category: {record['category']}", f"Area: {record['area']}",
        f"Description: {record['description']}",
    ]
    if record["price_band"]:
        lines.append(f"Price band: {record['price_band']}")
    if record["opening_info"]:
        lines.append(f"Opening information: {record['opening_info']}")
    if record["source_name"]:
        lines.append(f"Source: {record['source_name']}")
    if record["source_identifier"]:
        lines.append(f"Source identifier: {record['source_identifier']}")
    if record["source_url"]:
        lines.append(f"Source URL: {record['source_url']}")
    return "\n".join(lines)


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _optional_number(value: Any) -> float | None:
    return None if value is None else float(value)
