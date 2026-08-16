"""Google Maps normalizer starter."""

from typing import Any

from normalizers.common import empty_table_bundle


def normalize_google_maps_data(
    places: list[dict[str, Any]] | None = None,
    reviews: list[dict[str, Any]] | None = None,
) -> dict[str, list[dict]]:
    """Convert Google Maps records into final database table rows."""
    _ = places, reviews
    return empty_table_bundle()

