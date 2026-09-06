from typing import Any

from normalizers.common import empty_table_bundle
from normalizers.table_builder import (
    normalize_airbnb_accommodations,
    normalize_airbnb_amenities_and_links,
    normalize_airbnb_availability_offers,
    normalize_airbnb_images,
    normalize_airbnb_places,
    normalize_airbnb_source_records,
)


def normalize_airbnb_data(
    stays: list[dict[str, Any]] | None = None,
    scraping_run_id: str | None = None,
    now: str | None = None,
) -> dict[str, list[dict]]:
    """Convert Airbnb stays into database table rows."""
    stays = stays or []
    if now is None:
        raise ValueError("now is required for Airbnb normalization")
    if scraping_run_id is None:
        raise ValueError("scraping_run_id is required for Airbnb normalization")

    amenities, place_amenities = normalize_airbnb_amenities_and_links(stays, now)
    tables = empty_table_bundle()
    tables["places"] = normalize_airbnb_places(stays, now)
    tables["place_source_records"] = normalize_airbnb_source_records(stays, now)
    tables["accommodations"] = normalize_airbnb_accommodations(stays, now)
    tables["amenities"] = amenities
    tables["place_amenities"] = place_amenities
    tables["images"] = normalize_airbnb_images(stays, now)
    tables["availability_offers"] = normalize_airbnb_availability_offers(
        stays,
        scraping_run_id,
        now,
    )
    return tables
