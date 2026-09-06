import asyncio

from config.configuration import (
    TRIPADVISOR_BROWSER_PROFILE_DIR,
    ensure_project_dirs,
)
from database.create_tables import (
    fetch_existing_review_ids_by_place_source_ids,
    save_to_postgres,
)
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
    reviews = []
    tripadvisor_hotels = []
    tripadvisor_restaurants = []
    tripadvisor_attractions = []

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

    if not tripadvisor_hotels and not tripadvisor_restaurants and not tripadvisor_attractions:
        print("No Tripadvisor places were collected.")
        return

    tables = build_all_tables(
        [],
        reviews,
        [],
        tripadvisor_hotels,
        tripadvisor_restaurants,
        tripadvisor_attractions,
        [],
    )
    tables = save_all_table_outputs(tables)
    save_to_postgres(tables)


if __name__ == "__main__":
    asyncio.run(main())