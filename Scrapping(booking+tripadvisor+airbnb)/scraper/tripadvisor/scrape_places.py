"""Tripadvisor hotel scraper."""

import asyncio
import json
from copy import deepcopy
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import (
    ADULTS,
    CHECKIN,
    CHECKOUT,
    MAX_TRIPADVISOR_HOTEL_PAGES,
    ROOMS,
    TRIPADVISOR_GEO_ID,
    TRIPADVISOR_HOTEL_LIMIT,
    TRIPADVISOR_HOTELS_URL,
)
from utils.browser_helpers import accept_cookies, parse_request_body
from scraper.tripadvisor.parser import find_hotel_candidates, parse_tripadvisor_hotel


async def is_tripadvisor_access_restricted(page: Page) -> bool:
    try:
        page_text = (await page.locator("body").inner_text(timeout=3000)).lower()
    except Exception:
        return False
    return (
        "access is temporarily restricted" in page_text
        or "detected unusual activity" in page_text
        or "automated (bot) activity" in page_text
    )


def is_tripadvisor_hotel_request(request: Request) -> bool:
    if "/data/graphql/ids" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, list) or not body:
        return False
    first_item = body[0] if isinstance(body[0], dict) else {}
    variables = first_item.get("variables") or {}
    route = variables.get("route") or {}
    route_params = route.get("params") or {}
    return (
        variables.get("productId") == "Hotels"
        or route.get("page") == "HotelsFusion"
        or route_params.get("contentType") == "hotel"
    )


async def wait_for_tripadvisor_hotel_request(page: Page) -> Request | None:
    captured_request = None
    request_found = asyncio.Event()

    async def request_handler(request: Request) -> None:
        nonlocal captured_request
        if captured_request is None and is_tripadvisor_hotel_request(request):
            captured_request = request
            request_found.set()
            print("Captured the browser-generated Tripadvisor hotel API request.")

    page.on("request", request_handler)
    await page.goto(TRIPADVISOR_HOTELS_URL, wait_until="domcontentloaded", timeout=120_000)
    await accept_cookies(page)
    if await is_tripadvisor_access_restricted(page):
        print("Tripadvisor access is temporarily restricted. Skipping Tripadvisor hotels.")
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass
        return None

    print()
    print("Tripadvisor hotels page opened.")
    print("Complete any normal verification shown by Tripadvisor.")
    print("Wait until hotel cards appear.")
    print()

    for attempt in range(4):
        if request_found.is_set():
            break
        try:
            await page.wait_for_timeout(5000)
            await page.evaluate(
                'window.scrollTo({top: document.body.scrollHeight, behavior: "smooth"})'
            )
            await page.wait_for_timeout(2500)
            print(
                "Still waiting for a Tripadvisor hotel API request "
                f"after browser nudge {attempt + 1}/4..."
            )
        except Exception:
            continue

    try:
        if request_found.is_set():
            await asyncio.wait_for(request_found.wait(), timeout=1)
    except asyncio.TimeoutError:
        pass
    finally:
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass

    return captured_request


async def build_tripadvisor_headers(request: Request) -> dict[str, str]:
    original_headers = await request.all_headers()
    allowed = {
        "accept",
        "accept-language",
        "content-type",
        "origin",
        "referer",
        "sec-fetch-dest",
        "sec-fetch-mode",
        "sec-fetch-site",
        "user-agent",
    }
    headers = {
        name.lower(): value
        for name, value in original_headers.items()
        if name.lower() in allowed
    }
    headers["accept"] = "*/*"
    headers["content-type"] = "application/json"
    return headers


async def fetch_tripadvisor_graphql(
    page: Page,
    endpoint_url: str,
    headers: dict[str, str],
    body: list[dict[str, Any]],
) -> Any:
    result = await page.evaluate(
        """
        async ({url, headers, body}) => {
            const response = await fetch(url, {
                method: "POST",
                headers,
                credentials: "include",
                body: JSON.stringify(body)
            });
            const responseText = await response.text();
            let parsed;
            try { parsed = JSON.parse(responseText); }
            catch (error) { parsed = {parseError: String(error), responseText}; }
            return {ok: response.ok, status: response.status, statusText: response.statusText, data: parsed};
        }
        """,
        {"url": endpoint_url, "headers": headers, "body": body},
    )
    if not result.get("ok"):
        raise RuntimeError(
            f"Tripadvisor GraphQL request failed: "
            f"{result.get('status')} {result.get('statusText')}"
        )
    return result.get("data")


def update_tripadvisor_request_body(
    body: list[dict[str, Any]],
    offset: int,
) -> list[dict[str, Any]]:
    page_body = deepcopy(body)
    first_item = page_body[0]
    variables = first_item.get("variables")
    if not isinstance(variables, dict):
        variables = {}
        first_item["variables"] = variables

    travel_info = variables.get("travelInfo")
    if not isinstance(travel_info, dict):
        travel_info = {}
        variables["travelInfo"] = travel_info

    filters = variables.get("filters")
    if not isinstance(filters, dict):
        filters = {}
        variables["filters"] = filters

    variables["geoId"] = TRIPADVISOR_GEO_ID
    variables["offset"] = offset
    variables["limit"] = TRIPADVISOR_HOTEL_LIMIT
    variables["productId"] = "Hotels"
    variables["clientType"] = "DESKTOP"
    variables["viewType"] = "LIST"
    variables["sort"] = variables.get("sort") or "BEST_VALUE"
    variables["loadReviewSubratingAvgs"] = True
    variables["includePhotoSizes"] = True
    variables["loadMapSpecificData"] = True
    filters.setdefault("selectTravelersChoiceWinner", False)
    filters.setdefault("selectTravelersChoiceBOTBWinner", False)

    travel_info["usedDefaultDates"] = False
    travel_info["checkInDate"] = CHECKIN
    travel_info["checkOutDate"] = CHECKOUT
    travel_info["rooms"] = ROOMS
    travel_info["adults"] = ADULTS
    travel_info.setdefault("childrenAges", [])
    return page_body


def fallback_tripadvisor_hotel_request_body() -> list[dict[str, Any]]:
    return [
        {
            "variables": {
                "geoId": TRIPADVISOR_GEO_ID,
                "blenderId": None,
                "boundingBox": None,
                "centerAndRadius": None,
                "travelInfo": {
                    "usedDefaultDates": False,
                    "checkInDate": CHECKIN,
                    "checkOutDate": CHECKOUT,
                    "rooms": ROOMS,
                    "adults": ADULTS,
                    "childrenAges": [],
                },
                "currency": "USD",
                "pricingMode": None,
                "filters": {
                    "selectTravelersChoiceWinner": False,
                    "selectTravelersChoiceBOTBWinner": False,
                    "minRating": None,
                    "neighborhoodsOrNear": None,
                    "priceRange": None,
                    "amenities": None,
                    "brands": None,
                    "classes": None,
                    "styles": None,
                    "hoteltypes": None,
                    "categories": None,
                    "anyTags": None,
                    "hotelowners": None,
                },
                "offset": 0,
                "limit": TRIPADVISOR_HOTEL_LIMIT,
                "sort": "BEST_VALUE",
                "clientType": "DESKTOP",
                "loadMapSpecificData": True,
                "viewType": "LIST",
                "productId": "Hotels",
                "pageviewId": "jozani-ai-fallback",
                "sessionId": "jozani-ai-fallback",
                "route": {
                    "page": "HotelsFusion",
                    "params": {
                        "geoId": TRIPADVISOR_GEO_ID,
                        "contentType": "hotel",
                        "webVariant": "HotelsFusion",
                    },
                },
                "userEngagedFilters": False,
                "loadPoiThumbnail": False,
                "loadLocationSEOData": True,
                "loadLocationInfoData": False,
                "loadNearbyPointOfInterestPlaceType": True,
                "metaMarketingQueryString": "",
                "loadReviewSubratingAvgs": True,
                "isSplitMapView": True,
                "showContextualisedThumbnail": False,
                "polling": False,
                "tertiaryOffers": False,
                "includePhotoSizes": True,
                "requestNumber": 0,
            },
            "extensions": {"preRegisteredQueryId": "d0c469b55ff6a78a"},
        }
    ]


def fallback_tripadvisor_headers() -> dict[str, str]:
    return {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9,en-GB;q=0.8",
        "content-type": "application/json",
        "origin": "https://www.tripadvisor.com",
        "referer": TRIPADVISOR_HOTELS_URL,
    }


def extract_tripadvisor_hotels(payload: Any) -> list[dict[str, Any]]:
    parsed_hotels = []
    seen_ids = set()

    for candidate in find_hotel_candidates(payload):
        hotel = parse_tripadvisor_hotel(candidate)
        hotel_id = hotel.get("tripadvisor_hotel_id")
        name = hotel.get("name")
        if not hotel_id and not name:
            continue
        key = hotel_id or f"{name}|{hotel.get('latitude')}|{hotel.get('longitude')}"
        if key in seen_ids:
            continue
        seen_ids.add(key)
        parsed_hotels.append(hotel)

    return parsed_hotels


async def scrape_tripadvisor_hotels(
    context: BrowserContext,
) -> list[dict[str, Any]]:
    page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING TRIPADVISOR HOTELS")
        print("=" * 60)
        print(f"Tripadvisor hotels URL: {TRIPADVISOR_HOTELS_URL}")
        print(f"Check-in date: {CHECKIN}")
        print(f"Check-out date: {CHECKOUT}")
        print(f"Geo ID: {TRIPADVISOR_GEO_ID}")
        print()

        captured_request = await wait_for_tripadvisor_hotel_request(page)
        if captured_request is None:
            if await is_tripadvisor_access_restricted(page):
                return []
            print("No Tripadvisor hotel API request was captured.")
            print("Trying Tripadvisor hotel fallback GraphQL request.")
            original_body = fallback_tripadvisor_hotel_request_body()
            endpoint_url = "https://www.tripadvisor.com/data/graphql/ids"
            headers = fallback_tripadvisor_headers()
        else:
            original_body = parse_request_body(captured_request)
            if not isinstance(original_body, list) or not original_body:
                print("Could not parse the captured Tripadvisor request body.")
                print("Trying Tripadvisor hotel fallback GraphQL request.")
                original_body = fallback_tripadvisor_hotel_request_body()
                endpoint_url = "https://www.tripadvisor.com/data/graphql/ids"
                headers = fallback_tripadvisor_headers()
            else:
                endpoint_url = captured_request.url
                headers = await build_tripadvisor_headers(captured_request)
        all_hotels: dict[str, dict[str, Any]] = {}

        for page_number in range(MAX_TRIPADVISOR_HOTEL_PAGES):
            offset = page_number * TRIPADVISOR_HOTEL_LIMIT
            page_body = update_tripadvisor_request_body(original_body, offset)

            try:
                payload = await fetch_tripadvisor_graphql(
                    page=page,
                    endpoint_url=endpoint_url,
                    headers=headers,
                    body=page_body,
                )
            except Exception as error:
                print(f"Tripadvisor page {page_number + 1} failed: {error}")
                break

            hotels = extract_tripadvisor_hotels(payload)
            if not hotels:
                print(f"Tripadvisor offset {offset}: no hotels returned.")
                break

            added = 0
            for hotel in hotels:
                key = hotel.get("tripadvisor_hotel_id") or (
                    f"{hotel.get('name')}|{hotel.get('latitude')}|{hotel.get('longitude')}"
                )
                if key not in all_hotels:
                    all_hotels[key] = hotel
                    added += 1

            print(
                f"Tripadvisor page {page_number + 1:>3} | "
                f"offset {offset:>5} | received {len(hotels):>2} | "
                f"new {added:>2} | total unique {len(all_hotels)}"
            )

            if added == 0 or len(hotels) < TRIPADVISOR_HOTEL_LIMIT:
                break
            await page.wait_for_timeout(1200)

        return list(all_hotels.values())
    finally:
        await page.close()


async def scrape_tripadvisor_places(*args: Any, **kwargs: Any) -> list[dict[str, Any]]:
    """Backward-compatible starter name for the Tripadvisor package."""
    return await scrape_tripadvisor_hotels(*args, **kwargs)
