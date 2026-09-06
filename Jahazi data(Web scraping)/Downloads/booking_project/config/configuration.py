from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote_plus


BASE_DIR = Path(__file__).resolve().parents[1]
BROWSER_DIR = BASE_DIR / "browser"
BOOKING_BROWSER_PROFILE_DIR = BROWSER_DIR / "booking_browser_profile"
TRIPADVISOR_BROWSER_PROFILE_DIR = BROWSER_DIR / "tripadvisor_browser_profile"
AIRBNB_BROWSER_PROFILE_DIR = BROWSER_DIR / "airbnb_browser_profile"
BROWSER_PROFILE_DIR = BOOKING_BROWSER_PROFILE_DIR
OUTPUT_DIR = BASE_DIR / "output"
CSV_DIR = OUTPUT_DIR / "csv"
JSON_DIR = OUTPUT_DIR / "json"

SEARCH_TERM = "Mbweni, Zanzibar"
ADULTS = 2
ROOMS = 1
CHILDREN = 0

ROWS_PER_PAGE = 25
ATTRACTIONS_PER_PAGE = 15
REVIEWS_PER_PAGE = 25
MAX_HOTEL_PAGES = 10
MAX_ATTRACTION_PAGES = 10
MAX_TRIPADVISOR_HOTEL_PAGES = 10
MAX_TRIPADVISOR_RESTAURANT_PAGES = 10
MAX_TRIPADVISOR_ATTRACTION_PAGES = 10
MAX_REVIEW_PAGES_PER_HOTEL = 20

HEADLESS = False

CHECKIN_DATE = date.today()
CHECKOUT_DATE = CHECKIN_DATE + timedelta(days=1)
CHECKIN = CHECKIN_DATE.isoformat()
CHECKOUT = CHECKOUT_DATE.isoformat()

SEARCH_URL = (
    "https://www.booking.com/searchresults.en-gb.html"
    f"?ss={quote_plus(SEARCH_TERM)}"
    f"&ssne={quote_plus(SEARCH_TERM)}"
    f"&ssne_untouched={quote_plus(SEARCH_TERM)}"
    f"&checkin={CHECKIN}"
    f"&checkout={CHECKOUT}"
    f"&group_adults={ADULTS}"
    f"&no_rooms={ROOMS}"
    f"&group_children={CHILDREN}"
    "&order=class"
)

ATTRACTIONS_DEST_ID = "-2574828"
ATTRACTIONS_URL = (
    "https://www.booking.com/attractions/searchresults.en-gb.html"
    "?selected_currency=TZS"
    "&source=search_box"
    f"&start_date={CHECKIN}"
    f"&end_date={CHECKOUT}"
    f"&dest_id={quote_plus(ATTRACTIONS_DEST_ID)}"
)

TRIPADVISOR_GEO_ID = 482884
TRIPADVISOR_HOTEL_LIMIT = 30
TRIPADVISOR_HOTELS_URL = (
    "https://www.tripadvisor.com/"
    f"Hotels-g{TRIPADVISOR_GEO_ID}-Zanzibar_Island_Zanzibar_Archipelago-Hotels.html"
)
TRIPADVISOR_RESTAURANT_LIMIT = 30
TRIPADVISOR_RESTAURANTS_URL = (
    "https://www.tripadvisor.com/FindRestaurants"
    f"?geo={TRIPADVISOR_GEO_ID}"
    "&sort=POPULARITY"
    "&establishmentTypes=10591,11776,9900,9909"
    "&broadened=false"
)
TRIPADVISOR_ATTRACTION_LIMIT = 30
TRIPADVISOR_ATTRACTIONS_URL = (
    "https://www.tripadvisor.com/"
    f"Attractions-g{TRIPADVISOR_GEO_ID}-Activities-Zanzibar_Island_Zanzibar_Archipelago.html"
)

AIRBNB_STAYS_URL = (
    "https://www.airbnb.com/s/Zanzibar-Town--Tanzania/homes"
    "?refinement_paths%5B%5D=%2Fhomes"
    "&location=Zanzibar+Town%2C+Tanzania"
    f"&checkin={CHECKIN}"
    f"&checkout={CHECKOUT}"
    "&date_picker_type=calendar"
    f"&adults={ADULTS}"
    f"&children={CHILDREN}"
)
MAX_AIRBNB_STAY_PAGES = 10


def ensure_project_dirs() -> None:
    for path in [
        BOOKING_BROWSER_PROFILE_DIR,
        TRIPADVISOR_BROWSER_PROFILE_DIR,
        AIRBNB_BROWSER_PROFILE_DIR,
        CSV_DIR,
        JSON_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
