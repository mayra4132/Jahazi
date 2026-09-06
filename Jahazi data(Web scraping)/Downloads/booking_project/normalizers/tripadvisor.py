from typing import Any

from normalizers.common import empty_table_bundle
from normalizers.table_builder import (
    normalize_tripadvisor_accommodations,
    normalize_tripadvisor_activities,
    normalize_tripadvisor_amenities_and_links,
    normalize_tripadvisor_attraction_amenities_and_links,
    normalize_tripadvisor_attraction_availability_offers,
    normalize_tripadvisor_attraction_images,
    normalize_tripadvisor_attraction_places,
    normalize_tripadvisor_attraction_source_records,
    normalize_tripadvisor_attractions,
    normalize_tripadvisor_availability_offers,
    normalize_tripadvisor_hotel_places,
    normalize_tripadvisor_hotel_source_records,
    normalize_tripadvisor_images,
    normalize_tripadvisor_restaurant_amenities_and_links,
    normalize_tripadvisor_restaurant_images,
    normalize_tripadvisor_restaurant_places,
    normalize_tripadvisor_restaurant_source_records,
    normalize_tripadvisor_restaurants,
)


def normalize_tripadvisor_data(
    hotels: list[dict[str, Any]] | None = None,
    restaurants: list[dict[str, Any]] | None = None,
    attractions: list[dict[str, Any]] | None = None,
    scraping_run_id: str | None = None,
    now: str | None = None,
) -> dict[str, list[dict]]:
    """Convert Tripadvisor hotels, restaurants, and attractions into table rows."""
    hotels = hotels or []
    restaurants = restaurants or []
    attractions = attractions or []
    if now is None:
        raise ValueError("now is required for Tripadvisor normalization")
    if scraping_run_id is None:
        raise ValueError("scraping_run_id is required for Tripadvisor normalization")

    hotel_amenities, hotel_place_amenities = normalize_tripadvisor_amenities_and_links(
        hotels,
        now,
    )
    restaurant_amenities, restaurant_place_amenities = (
        normalize_tripadvisor_restaurant_amenities_and_links(restaurants, now)
    )
    attraction_amenities, attraction_place_amenities = (
        normalize_tripadvisor_attraction_amenities_and_links(attractions, now)
    )

    tables = empty_table_bundle()
    tables["places"] = (
        normalize_tripadvisor_hotel_places(hotels, now)
        + normalize_tripadvisor_restaurant_places(restaurants, now)
        + normalize_tripadvisor_attraction_places(attractions, now)
    )
    tables["place_source_records"] = (
        normalize_tripadvisor_hotel_source_records(hotels, now)
        + normalize_tripadvisor_restaurant_source_records(restaurants, now)
        + normalize_tripadvisor_attraction_source_records(attractions, now)
    )
    tables["accommodations"] = normalize_tripadvisor_accommodations(hotels, now)
    tables["restaurants"] = normalize_tripadvisor_restaurants(restaurants, now)
    tables["attractions"] = normalize_tripadvisor_attractions(attractions, now)
    tables["activities"] = normalize_tripadvisor_activities(attractions, now)
    tables["amenities"] = hotel_amenities + restaurant_amenities + attraction_amenities
    tables["place_amenities"] = (
        hotel_place_amenities + restaurant_place_amenities + attraction_place_amenities
    )
    tables["images"] = (
        normalize_tripadvisor_images(hotels, now)
        + normalize_tripadvisor_restaurant_images(restaurants, now)
        + normalize_tripadvisor_attraction_images(attractions, now)
    )
    tables["availability_offers"] = normalize_tripadvisor_availability_offers(
        hotels,
        scraping_run_id,
        now,
    ) + normalize_tripadvisor_attraction_availability_offers(
        attractions,
        scraping_run_id,
        now,
    )
    return tables
