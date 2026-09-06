import asyncio

from config.configuration import (
    BOOKING_BROWSER_PROFILE_DIR,
    ensure_project_dirs,
)
from database.create_tables import (
    fetch_existing_review_ids_by_hotel,
    save_to_postgres,
)
from scraper.booking.scrape_reviews import scrape_reviews_for_hotels
from scraper.booking.scrape_stays import scrape_hotels_in_context
from normalizers.table_builder import build_all_tables
from utils.browser_helpers import close_context, launch_context
from utils.file_manager import save_all_table_outputs


async def main() -> None:
    ensure_project_dirs()
    hotels = []
    reviews = []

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
    finally:
        await close_context(booking_context)

    if not hotels:
        print("No hotels were collected.")
        return

    tables = build_all_tables(
        hotels,
        reviews,
        [],
        [],
        [],
        [],
        [],
    )
    tables = save_all_table_outputs(tables)
    save_to_postgres(tables)


if __name__ == "__main__":
    asyncio.run(main())
