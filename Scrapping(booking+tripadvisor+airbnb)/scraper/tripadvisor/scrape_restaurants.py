"""Tripadvisor restaurant scraper."""

import asyncio
import json
import re
from copy import deepcopy
from datetime import datetime
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import (
    JSON_DIR,
    MAX_TRIPADVISOR_RESTAURANT_PAGES,
    TRIPADVISOR_GEO_ID,
    TRIPADVISOR_RESTAURANT_LIMIT,
    TRIPADVISOR_RESTAURANTS_URL,
)


DEBUG_DIR = JSON_DIR / "tripadvisor" / "debug"


def save_tripadvisor_restaurant_debug(name: str, payload: Any) -> None:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = DEBUG_DIR / f"tripadvisor_restaurants_{name}_{timestamp}.json"
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"Saved Tripadvisor restaurants debug payload: {path}")
from utils.browser_helpers import accept_cookies, collect_page_debug, parse_request_body
from scraper.tripadvisor.parser import (
    find_restaurant_candidates,
    parse_tripadvisor_restaurant,
    text_value,
)
from scraper.tripadvisor.scrape_places import (
    build_tripadvisor_headers,
    fetch_tripadvisor_graphql,
    is_tripadvisor_access_restricted,
)


def is_tripadvisor_restaurant_request(request: Request) -> bool:
    if "/data/graphql/ids" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, list) or not body:
        return False

    body_text = str(body)
    if "FindRestaurants" in body_text:
        return True
    if "Restaurants" in body_text and "geoId" in body_text:
        return True

    for item in body:
        if not isinstance(item, dict):
            continue
        variables = item.get("variables") or {}
        if variables.get("page") == "Restaurants":
            params = variables.get("params") or {}
            if params.get("geoId") not in (None, ""):
                return True
        request_values = variables.get("request")
        if isinstance(request_values, list):
            return any(
                isinstance(request_item, dict)
                and request_item.get("servlet_name") == "FindRestaurants"
                for request_item in request_values
            )
    return False


async def wait_for_tripadvisor_restaurant_request(page: Page) -> Request | None:
    captured_request = None
    request_found = asyncio.Event()

    async def request_handler(request: Request) -> None:
        nonlocal captured_request
        if captured_request is None and is_tripadvisor_restaurant_request(request):
            captured_request = request
            request_found.set()
            print("Captured the browser-generated Tripadvisor restaurant API request.")

    page.on("request", request_handler)
    await page.goto(
        TRIPADVISOR_RESTAURANTS_URL,
        wait_until="domcontentloaded",
        timeout=120_000,
    )
    await accept_cookies(page)
    if await is_tripadvisor_access_restricted(page):
        print("Tripadvisor access is temporarily restricted. Skipping Tripadvisor restaurants.")
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass
        return None

    print()
    print("Tripadvisor restaurants page opened.")
    print("Complete any normal verification shown by Tripadvisor.")
    print("Wait until restaurant cards appear.")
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
                "Still waiting for a Tripadvisor restaurant API request "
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


def update_restaurant_request_body(
    body: list[dict[str, Any]],
    offset: int,
) -> list[dict[str, Any]]:
    page_body = deepcopy(body)

    for item in page_body:
        if not isinstance(item, dict):
            continue
        variables = item.setdefault("variables", {})
        request_values = variables.get("request")
        if isinstance(request_values, list):
            for request_item in request_values:
                if not isinstance(request_item, dict):
                    continue
                if request_item.get("servlet_name") == "FindRestaurants":
                    request_item["geo_id"] = TRIPADVISOR_GEO_ID
                    request_item["location_id"] = 0
                    request_item["offset"] = offset
                    request_item["limit"] = TRIPADVISOR_RESTAURANT_LIMIT
        params = variables.get("params")
        if isinstance(params, dict):
            if params.get("geoId") not in (None, "") or variables.get("page") == "Restaurants":
                params["geoId"] = TRIPADVISOR_GEO_ID
                params["offset"] = offset
        if "offset" in variables:
            variables["offset"] = offset
        if "limit" in variables:
            variables["limit"] = TRIPADVISOR_RESTAURANT_LIMIT

    return page_body


def fallback_tripadvisor_restaurant_request_body() -> list[dict[str, Any]]:
    return [
        {
            "variables": {
                "page": "FindRestaurants",
                "platform": "mobileweb",
            },
            "extensions": {"preRegisteredQueryId": "928136d2240e1ed3"},
        },
        {
            "variables": {
                "page": "FindRestaurants",
                "locale": "en-US",
                "platform": "mobileweb",
                "id": str(TRIPADVISOR_GEO_ID),
                "urlRoute": None,
            },
            "extensions": {"preRegisteredQueryId": "46dcf3e69ea8ba5a"},
        },
        {
            "variables": {
                "page": "Restaurants",
                "params": {
                    "geoId": TRIPADVISOR_GEO_ID,
                    "offset": 0,
                },
            },
            "extensions": {"preRegisteredQueryId": "a36624fe48743f44"},
        },
    ]


def fallback_tripadvisor_restaurant_headers() -> dict[str, str]:
    return {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9",
        "content-type": "application/json",
        "origin": "https://www.tripadvisor.com",
        "referer": TRIPADVISOR_RESTAURANTS_URL,
    }


def extract_tripadvisor_restaurants(payload: Any) -> list[dict[str, Any]]:
    parsed_restaurants = []
    seen_ids = set()

    for candidate in find_restaurant_candidates(payload):
        restaurant = parse_tripadvisor_restaurant(candidate)
        restaurant_id = restaurant.get("tripadvisor_restaurant_id")
        name = restaurant.get("name")
        if not restaurant_id and not name:
            continue
        key = restaurant_id or (
            f"{name}|{restaurant.get('latitude')}|{restaurant.get('longitude')}"
        )
        if key in seen_ids:
            continue
        seen_ids.add(key)
        parsed_restaurants.append(restaurant)

    return parsed_restaurants


def first_canonical_restaurant_url(payload: Any) -> str | None:
    if isinstance(payload, dict):
        value = payload.get("webLinkUrl")
        if isinstance(value, str) and value.startswith("/Restaurants-"):
            return "https://www.tripadvisor.com" + value
        for child in payload.values():
            found = first_canonical_restaurant_url(child)
            if found:
                return found
    elif isinstance(payload, list):
        for child in payload:
            found = first_canonical_restaurant_url(child)
            if found:
                return found
    return None


def dedupe_restaurants(restaurants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for restaurant in restaurants:
        key = restaurant.get("tripadvisor_restaurant_id") or (
            f"{restaurant.get('name')}|"
            f"{restaurant.get('latitude')}|"
            f"{restaurant.get('longitude')}"
        )
        if key and key not in unique:
            unique[key] = restaurant
    return list(unique.values())


async def extract_visible_tripadvisor_restaurants(page: Page) -> list[dict[str, Any]]:
    try:
        raw_items = await page.evaluate(
            """
            () => {
                const text = (el) => (el?.innerText || el?.textContent || '').trim();
                const items = [];
                const seen = new Set();
                const selectors = [
                    'a[href*="Restaurant_Review"]',
                    'a[href*="/Restaurant_Review"]'
                ];
                for (const link of document.querySelectorAll(selectors.join(','))) {
                    const href = link.href;
                    if (!href || seen.has(href)) continue;
                    const card = link.closest('article, [data-automation], [data-testid], div');
                    const label = text(link) || text(card);
                    if (!label || label.length < 3) continue;
                    seen.add(href);
                    items.push({
                        name: label.split('\\n').map((part) => part.trim()).filter(Boolean)[0],
                        property_url: href,
                        description_summary: text(card).slice(0, 500)
                    });
                }
                return items.slice(0, 80);
            }
            """
        )
    except Exception:
        return []

    restaurants = []
    for raw_item in raw_items:
        url = raw_item.get("property_url")
        match = re.search(r"-d(\d+)-", str(url or ""))
        source_id = match.group(1) if match else None
        restaurants.append(
            {
                "tripadvisor_restaurant_id": source_id,
                "name": text_value(raw_item.get("name")),
                "property_url": url,
                "description_summary": text_value(raw_item.get("description_summary")),
                "raw": raw_item,
            }
        )
    restaurants = dedupe_restaurants(restaurants)
    if restaurants:
        print(f"Tripadvisor visible HTML fallback found {len(restaurants)} restaurants.")
    else:
        debug = await collect_page_debug(
            page,
            {
                "restaurant_links": 'a[href*="Restaurant_Review"]',
                "all_links": "a",
            },
        )
        print(
            "Tripadvisor visible restaurant fallback found 0 restaurants. "
            f"Page title: {debug.get('title')!r}; restricted: {debug.get('looks_restricted')}"
        )
        save_tripadvisor_restaurant_debug("visible_fallback_no_restaurants", debug)
    return restaurants


async def scrape_tripadvisor_restaurants(
    context: BrowserContext,
) -> list[dict[str, Any]]:
    page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING TRIPADVISOR RESTAURANTS")
        print("=" * 60)
        print(f"Tripadvisor restaurants URL: {TRIPADVISOR_RESTAURANTS_URL}")
        print(f"Geo ID: {TRIPADVISOR_GEO_ID}")
        print()

        captured_request = await wait_for_tripadvisor_restaurant_request(page)
        if captured_request is None:
            print("No Tripadvisor restaurant API request was captured.")
            print("Trying Tripadvisor restaurant fallback GraphQL request.")
            original_body = fallback_tripadvisor_restaurant_request_body()
            endpoint_url = "https://www.tripadvisor.com/data/graphql/ids"
            headers = fallback_tripadvisor_restaurant_headers()
        else:
            original_body = parse_request_body(captured_request)
            if not isinstance(original_body, list) or not original_body:
                print("Could not parse the captured Tripadvisor restaurant request body.")
                print("Trying Tripadvisor restaurant fallback GraphQL request.")
                original_body = fallback_tripadvisor_restaurant_request_body()
                endpoint_url = "https://www.tripadvisor.com/data/graphql/ids"
                headers = fallback_tripadvisor_restaurant_headers()
            else:
                endpoint_url = captured_request.url
                headers = await build_tripadvisor_headers(captured_request)
        all_restaurants: dict[str, dict[str, Any]] = {}

        for page_number in range(MAX_TRIPADVISOR_RESTAURANT_PAGES):
            offset = page_number * TRIPADVISOR_RESTAURANT_LIMIT
            page_body = update_restaurant_request_body(original_body, offset)

            try:
                payload = await fetch_tripadvisor_graphql(
                    page=page,
                    endpoint_url=endpoint_url,
                    headers=headers,
                    body=page_body,
                )
            except Exception as error:
                print(f"Tripadvisor restaurants page {page_number + 1} failed: {error}")
                break

            restaurants = extract_tripadvisor_restaurants(payload)
            if not restaurants:
                print(f"Tripadvisor restaurant offset {offset}: no restaurants returned.")
                if page_number == 0:
                    save_tripadvisor_restaurant_debug(
                        "payload_no_restaurants",
                        {
                            "body": page_body,
                            "payload": payload,
                        },
                    )
                    visible_restaurants = await extract_visible_tripadvisor_restaurants(page)
                    if visible_restaurants:
                        return visible_restaurants

                    canonical_url = first_canonical_restaurant_url(payload)
                    if canonical_url:
                        print(f"Trying Tripadvisor canonical restaurants URL: {canonical_url}")
                        try:
                            await page.goto(
                                canonical_url,
                                wait_until="domcontentloaded",
                                timeout=120_000,
                            )
                            await accept_cookies(page)
                            visible_restaurants = await extract_visible_tripadvisor_restaurants(page)
                            if visible_restaurants:
                                return visible_restaurants
                        except Exception as error:
                            print(f"Tripadvisor canonical restaurant page failed: {error}")
                break

            added = 0
            for restaurant in restaurants:
                key = restaurant.get("tripadvisor_restaurant_id") or (
                    f"{restaurant.get('name')}|"
                    f"{restaurant.get('latitude')}|"
                    f"{restaurant.get('longitude')}"
                )
                if key not in all_restaurants:
                    all_restaurants[key] = restaurant
                    added += 1

            print(
                f"Tripadvisor restaurants page {page_number + 1:>3} | "
                f"offset {offset:>5} | received {len(restaurants):>2} | "
                f"new {added:>2} | total unique {len(all_restaurants)}"
            )

            if added == 0 or len(restaurants) < TRIPADVISOR_RESTAURANT_LIMIT:
                break
            await page.wait_for_timeout(1200)

        return list(all_restaurants.values())
    finally:
        await page.close()
