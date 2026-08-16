# Final Jozani AI Database

This project collects Zanzibar tourism data from Booking.com, Tripadvisor, Airbnb, and Google Maps, then saves it into a normalized PostgreSQL database and CSV/JSON output files.

The current scraper collects Booking.com accommodations, Booking.com hotel reviews, Booking.com attractions/products, Tripadvisor hotel listings, Tripadvisor restaurant listings, Tripadvisor Things To Do attraction products, Tripadvisor reviews when review data is exposed, and Airbnb stay listings and reviews when exposed. The database design is also prepared for future Google Maps collection.

## Project Structure

```text
final_Jozani_AI_Database/
|-- browser/
|   |-- booking_browser_profile/
|   |-- tripadvisor_browser_profile/
|   `-- airbnb_browser_profile/
|-- config/
|   |-- configuration.py
|   `-- database.py
|-- scraper/
|   |-- booking/
|   |   |-- parser.py
|   |   |-- scrape_stays.py
|   |   |-- scrape_reviews.py
|   |   `-- scrape_attractions.py
|   |-- tripadvisor/
|   |-- google_maps/
|   `-- airbnb/
|-- normalizers/
|   |-- booking.py
|   |-- tripadvisor.py
|   |-- google_maps.py
|   |-- airbnb.py
|   |-- common.py
|   `-- table_builder.py
|-- database/
|   |-- models.py
|   `-- create_tables.py
|-- utils/
|   |-- browser_helpers.py
|   |-- file_manager.py
|   `-- helpers.py
|-- output/
|   |-- csv/
|   `-- json/
|-- requirements.txt
|-- .env
|-- .env.example
|-- .gitignore
|-- README.md
`-- main.py
```

## Database

The PostgreSQL database name is configured in `.env`.

Default local settings:

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=booking_data
PGUSER=postgres
PGPASSWORD=your_password_here
```

If the database does not exist, the code tries to create it automatically by connecting first to the default `postgres` database.

## Tables

The final database design contains 18 normalized tables:

1. `sources`
2. `place_types`
3. `locations`
4. `places`
5. `place_source_records`
6. `accommodations`
7. `restaurants`
8. `attractions`
9. `activities`
10. `amenities`
11. `place_amenities`
12. `images`
13. `reviewers`
14. `reviews`
15. `review_responses`
16. `scraping_runs`
17. `availability_offers`
18. `place_policies`

The scraper currently fills Booking.com, Tripadvisor, and Airbnb stay data into the accommodation-related tables. Tripadvisor restaurant data is saved into the restaurant, image, amenity, place, and source-record tables. Booking.com and Tripadvisor attraction/activity data is saved into the attraction, activity, image, amenity, offer, policy, place, and source-record tables.

## Code Flow

The project is now separated by responsibility:

1. `scraper/<platform>/` collects raw website/API data.
2. `utils/browser_helpers.py` contains shared Playwright request, cookie, and browser-context helpers.
3. `normalizers/` converts raw platform data into the final database table rows.
4. `utils/file_manager.py` writes CSV and JSON output files only.
5. `database/create_tables.py` creates tables and saves rows into PostgreSQL.

The top-level `scraper/` folder no longer contains loose scraper files. Booking.com scraping logic is inside `scraper/booking/`.

## Setup

Open PowerShell in the project folder:

```powershell
cd C:\Users\Administrator\Downloads\booking_project
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install required packages:

```powershell
python -m pip install -r requirements.txt
```

Install Playwright Chromium:

```powershell
python -m playwright install chromium
```

## Run

```powershell
python main.py
```

A Chromium browser window will open. Complete any normal Booking.com verification if it appears, then wait until the search results load.

The program then opens the Booking.com Attractions search page and captures the attractions GraphQL request before paginating attraction products. After that, it opens Tripadvisor hotel, restaurant, and Things To Do pages and captures the matching Tripadvisor GraphQL requests before paginating listings where pagination data is exposed. It also opens Airbnb stays search and captures Airbnb stay/listing GraphQL responses.

Tripadvisor reviews are collected after Tripadvisor places are found. Existing review IDs are loaded from PostgreSQL by `place_source_id`, so the scraper can stop when it reaches reviews that are already saved.

The captured Airbnb `LocationContextPlacesQuery` endpoint is for stay/map listing context. It can provide stay listing IDs, names, coordinates, prices, ratings, images, and badges when those fields are exposed. It is not an Airbnb review endpoint.

For details about what Booking.com can and cannot provide, see `BOOKING_DATA_COVERAGE.md`.

For the multi-platform scraper layout, see `PLATFORM_SCRAPER_STRUCTURE.md`.

## Date Behavior

The scraper uses the current day automatically:

- Check-in: today
- Check-out: tomorrow

These values are defined in `config/configuration.py`.

## Output Files

After a successful run, files are saved in:

```text
output/csv/common/
output/json/common/
output/csv/booking/
output/json/booking/
output/csv/tripadvisor/
output/json/tripadvisor/
output/csv/airbnb/
output/json/airbnb/
```

Common master/system tables such as `sources`, `place_types`, `locations`, and `scraping_runs` are saved under `common`.

Platform-specific tables are saved only inside that platform's folder. For example, Booking.com hotel data goes under `output/csv/booking/` and `output/json/booking/`, while Tripadvisor data goes under `output/csv/tripadvisor/` and `output/json/tripadvisor/`.

Per-place review files are also kept inside the matching platform folder:

```text
output/csv/<platform>/reviews/<category>/
output/json/<platform>/reviews/<category>/
```

The scraper does not write table files directly into the root `output/csv/` or `output/json/` folders.

## Browser Profiles

The folders below store persistent Chromium profiles used by Playwright:

```text
browser/booking_browser_profile/
browser/tripadvisor_browser_profile/
browser/airbnb_browser_profile/
```

They may contain cookies, session data, and browser cache. Each platform uses its own profile, so Booking.com, Tripadvisor, and Airbnb do not overwrite each other's cookies. Keeping these folders can reduce repeated verification. Deleting one is allowed, but that platform may ask for verification again on the next run.

## Notes

- Previous old tables are not deleted automatically.
- The current database remains `booking_data` unless you change `PGDATABASE` in `.env`.
- The scraper saves only what Booking.com returns and what the page/API exposes during the run.
- Hotel pages are opened after search results so the scraper can collect more visible facilities, gallery images, and policies.
- Review dates and stayed/visit dates are stored separately.
