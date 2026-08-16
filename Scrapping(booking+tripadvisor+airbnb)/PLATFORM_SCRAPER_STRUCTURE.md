# Platform Scraper Structure

Each external source should have its own folder under `scraper/`.

```text
scraper/
|-- booking/
|-- tripadvisor/
|-- google_maps/
`-- airbnb/
```

Each platform folder should contain scraper files and parser helpers for that platform only.

The professional workflow is:

```text
scraper/<platform>/
    Collect raw data from the website or API.

normalizers/<platform>.py
    Convert raw platform records into the final 18-table Jozani AI schema.

normalizers/table_builder.py
    Builds the complete table bundle for one scraper run.

utils/browser_helpers.py
    Shared Playwright browser, request-body, cookie, and fetch helpers.

utils/file_manager.py
    Save table rows to CSV and JSON only.

database/
    Create tables and insert/upsert normalized rows.
```

## Current Status

Booking.com is implemented in:

- `scraper/booking/scrape_stays.py`
- `scraper/booking/scrape_reviews.py`
- `scraper/booking/scrape_attractions.py`

Tripadvisor hotels are implemented in `scraper/tripadvisor/scrape_places.py`.

Tripadvisor restaurants are implemented in `scraper/tripadvisor/scrape_restaurants.py`.

Tripadvisor Things To Do attraction products are implemented in `scraper/tripadvisor/scrape_attractions.py`.

Airbnb stays and exposed reviews are implemented in:

- `scraper/airbnb/scrape_stays.py`
- `scraper/airbnb/scrape_reviews.py`

Google Maps currently contains starter files only. It returns empty lists until its request captures, API method, or page scraping logic is added.

## Rule For New Platforms

Do not insert directly into PostgreSQL inside platform scraper files.

Use this flow:

```text
raw records -> parser -> normalizer -> database save
```

This keeps the database clean and makes it easier to debug each platform separately.
