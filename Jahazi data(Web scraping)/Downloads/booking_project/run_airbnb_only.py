import asyncio

from config.configuration import (
    AIRBNB_BROWSER_PROFILE_DIR,
    ensure_project_dirs,
)
from database.create_tables import (
    fetch_existing_review_ids_by_place_source_ids,
    save_to_postgres,
)
from scraper.airbnb.scrape_reviews import (
    airbnb_review_place_source_ids,
    scrape_airbnb_reviews,
)
from scraper.airbnb.scrape_stays import scrape_airbnb_stays
from normalizers.table_builder import build_all_tables
from utils.browser_helpers import close_context, launch_context
from utils.file_manager import save_all_table_outputs


async def main() -> None:
    ensure_project_dirs()
    airbnb_stays = []
    reviews = []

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

    if not airbnb_stays:
        print("No Airbnb stays were collected.")
        return

    tables = build_all_tables(
        [],
        reviews,
        [],
        [],
        [],
        [],
        airbnb_stays,
    )
    tables = save_all_table_outputs(tables)
    save_to_postgres(tables)


if __name__ == "__main__":
    asyncio.run(main())
