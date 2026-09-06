import asyncio

from config.configuration import (
    AIRBNB_BROWSER_PROFILE_DIR,
    BOOKING_BROWSER_PROFILE_DIR,
    TRIPADVISOR_BROWSER_PROFILE_DIR,
    ensure_project_dirs,
)
from database.create_tables import (
    fetch_existing_review_ids_by_hotel,
    fetch_existing_review_ids_by_place_source_ids,
    save_to_postgres,
)
from scraper.booking.scrape_attractions import scrape_attractions_in_context
from scraper.booking.scrape_reviews import scrape_reviews_for_hotels
from scraper.booking.scrape_stays import scrape_hotels_in_context
from scraper.airbnb.scrape_reviews import (
    airbnb_review_place_source_ids,
    scrape_airbnb_reviews,
)
from scraper.airbnb.scrape_stays import scrape_airbnb_stays
from scraper.tripadvisor.scrape_attractions import scrape_tripadvisor_attractions
from scraper.tripadvisor.scrape_places import scrape_tripadvisor_hotels
from scraper.tripadvisor.scrape_restaurants import scrape_tripadvisor_restaurants
from scraper.tripadvisor.scrape_reviews import (
    scrape_tripadvisor_reviews,
    tripadvisor_review_place_source_ids,
)
from normalizers.table_builder import build_all_tables
from utils.browser_helpers import close_context, launch_context
from utils.file_manager import save_all_table_outputs


async def main() -> None:
    ensure_project_dirs()
    hotels = []
    reviews = []
    attractions = []
    tripadvisor_hotels = []
    tripadvisor_restaurants = []
    tripadvisor_attractions = []
    airbnb_stays = []

    booking_context = await launch_context(
        BOOKING_BROWSER_PROFILE_DIR,
        "Booking.com",
    )
    try:
        hotels = await scrape_hotels_in_context(booking_context)

        if hotels:
            existing_review_ids = fetch_existing_review_ids_by_hotel(hotels)
            reviews = await scrape_reviews_for_hotels(
                booking_context,
                hotels,
                existing_review_ids,
            )

        attractions = await scrape_attractions_in_context(booking_context)
    finally:
        await close_context(booking_context)

    tripadvisor_context = await launch_context(
        TRIPADVISOR_BROWSER_PROFILE_DIR,
        "Tripadvisor",
    )
    try:
        tripadvisor_hotels = await scrape_tripadvisor_hotels(tripadvisor_context)
        tripadvisor_restaurants = await scrape_tripadvisor_restaurants(
            tripadvisor_context,
        )
        tripadvisor_attractions = await scrape_tripadvisor_attractions(
            tripadvisor_context,
        )
        tripadvisor_place_source_ids = tripadvisor_review_place_source_ids(
            tripadvisor_hotels,
            tripadvisor_restaurants,
            tripadvisor_attractions,
        )
        existing_tripadvisor_review_ids = (
            fetch_existing_review_ids_by_place_source_ids(
                tripadvisor_place_source_ids,
            )
        )
        reviews.extend(
            await scrape_tripadvisor_reviews(
                tripadvisor_context,
                tripadvisor_hotels,
                tripadvisor_restaurants,
                tripadvisor_attractions,
                existing_tripadvisor_review_ids,
            )
        )
    finally:
        await close_context(tripadvisor_context)

    airbnb_context = await launch_context(
        AIRBNB_BROWSER_PROFILE_DIR,
        "Airbnb",
    )
    try:
        airbnb_stays = await scrape_airbnb_stays(airbnb_context)
        airbnb_place_source_ids = airbnb_review_place_source_ids(airbnb_stays)
        existing_airbnb_review_ids = fetch_existing_review_ids_by_place_source_ids(
            airbnb_place_source_ids,
        )
        reviews.extend(
            await scrape_airbnb_reviews(
                airbnb_context,
                airbnb_stays,
                existing_airbnb_review_ids,
            )
        )
    finally:
        await close_context(airbnb_context)

    if (
        not hotels
        and not attractions
        and not tripadvisor_hotels
        and not tripadvisor_restaurants
        and not tripadvisor_attractions
        and not airbnb_stays
    ):
        print("No hotels or attractions were collected.")
        return

    tables = build_all_tables(
        hotels,
        reviews,
        attractions,
        tripadvisor_hotels,
        tripadvisor_restaurants,
        tripadvisor_attractions,
        airbnb_stays,
    )
    tables = save_all_table_outputs(tables)
    save_to_postgres(tables)


if __name__ == "__main__":
    asyncio.run(main())
