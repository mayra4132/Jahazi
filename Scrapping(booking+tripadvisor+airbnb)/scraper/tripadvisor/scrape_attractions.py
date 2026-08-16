"""Tripadvisor Things To Do / attraction products scraper."""

import asyncio
import json
import re
from copy import deepcopy
from datetime import datetime
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import (
    ADULTS,
    CHECKIN,
    CHECKOUT,
    JSON_DIR,
    MAX_TRIPADVISOR_ATTRACTION_PAGES,
    TRIPADVISOR_ATTRACTIONS_URL,
    TRIPADVISOR_GEO_ID,
)
from utils.browser_helpers import accept_cookies, collect_page_debug, parse_request_body
from scraper.tripadvisor.parser import (
    find_attraction_candidates,
    parse_tripadvisor_attraction,
    text_value,
)
from scraper.tripadvisor.scrape_places import (
    build_tripadvisor_headers,
    fetch_tripadvisor_graphql,
    is_tripadvisor_access_restricted,
)


DEBUG_DIR = JSON_DIR / "tripadvisor" / "debug"


def save_tripadvisor_attraction_debug(name: str, payload: Any) -> None:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = DEBUG_DIR / f"tripadvisor_attractions_{name}_{timestamp}.json"
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"Saved Tripadvisor attractions debug payload: {path}")


def is_tripadvisor_attraction_request(request: Request) -> bool:
    if "/data/graphql/ids" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, list) or not body:
        return False

    body_text = str(body)
    if "AttractionProductsFusion" not in body_text:
        return False
    return "contentType" in body_text and "attraction_product" in body_text


def is_tripadvisor_attractions_request(request: Request) -> bool:
    return is_tripadvisor_attraction_request(request)


async def wait_for_tripadvisor_attraction_request(page: Page) -> Request | None:
    captured_request = None
    attraction_response_found = asyncio.get_running_loop().create_future()
    candidate_requests: list[Request] = []

    async def request_handler(request: Request) -> None:
        if "/data/graphql/ids" in request.url and request.method == "POST":
            candidate_requests.append(request)

    async def response_handler(response) -> None:
        nonlocal captured_request
        if captured_request is not None:
            return
        request = response.request
        if not is_tripadvisor_attractions_request(request):
            return
        try:
            payload = await response.json()
        except Exception:
            return
        attractions = extract_tripadvisor_attractions(payload)
        if not attractions:
            save_tripadvisor_attraction_debug(
                "matched_request_without_products",
                {
                    "url": request.url,
                    "body": parse_request_body(request),
                    "payload": payload,
                },
            )
            return
        captured_request = request
        if not attraction_response_found.done():
            attraction_response_found.set_result(True)
        print(
            "Captured Tripadvisor attractions API request "
            f"with {len(attractions)} attraction records."
        )

    page.on("request", request_handler)
    page.on("response", response_handler)
    await page.goto(
        TRIPADVISOR_ATTRACTIONS_URL,
        wait_until="domcontentloaded",
        timeout=120_000,
    )
    await accept_cookies(page)
    if await is_tripadvisor_access_restricted(page):
        print("Tripadvisor access is temporarily restricted. Skipping Tripadvisor Things To Do.")
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass
        try:
            page.remove_listener("response", response_handler)
        except Exception:
            pass
        return None

    print()
    print("Tripadvisor Things To Do page opened.")
    print("Complete any normal verification shown by Tripadvisor.")
    print("Wait until attraction/product cards appear.")
    print()

    for attempt in range(5):
        if captured_request is not None:
            break
        try:
            await page.wait_for_timeout(5000)
            await page.evaluate(
                'window.scrollTo({top: document.body.scrollHeight, behavior: "smooth"})'
            )
            await page.wait_for_timeout(2500)
            print(
                "Still waiting for a Tripadvisor attractions API request "
                f"after browser nudge {attempt + 1}/5..."
            )
        except Exception:
            continue

    try:
        if captured_request is not None:
            await asyncio.wait_for(attraction_response_found, timeout=1)
    except asyncio.TimeoutError:
        pass
    except Exception:
        pass
    finally:
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass
        try:
            page.remove_listener("response", response_handler)
        except Exception:
            pass

    if captured_request is None and candidate_requests:
        save_tripadvisor_attraction_debug(
            "request_not_matched",
            {
                "candidate_count": len(candidate_requests),
                "last_url": candidate_requests[-1].url,
                "last_body": parse_request_body(candidate_requests[-1]),
            },
        )

    return captured_request


async def extract_embedded_tripadvisor_attractions(page: Page) -> list[dict[str, Any]]:
    try:
        script_texts = await page.evaluate(
            """
            () => Array.from(document.querySelectorAll('script'))
                .map((script) => script.textContent || '')
                .filter((text) =>
                    text.includes('attraction_product') ||
                    text.includes('AttractionProductsFusion') ||
                    text.includes('Attraction_Review')
                )
                .slice(0, 20)
            """
        )
    except Exception:
        return []

    attractions: list[dict[str, Any]] = []
    for script_text in script_texts:
        try:
            parsed = json.loads(script_text)
        except Exception:
            continue
        attractions.extend(extract_tripadvisor_attractions(parsed))
    return dedupe_attractions(attractions)


async def extract_visible_tripadvisor_attractions(page: Page) -> list[dict[str, Any]]:
    embedded = await extract_embedded_tripadvisor_attractions(page)
    if embedded:
        print(f"Tripadvisor HTML embedded fallback found {len(embedded)} attractions.")
        return embedded

    try:
        raw_items = await page.evaluate(
            """
            () => {
                const text = (el) => (el?.innerText || el?.textContent || '').trim();
                const items = [];
                const seen = new Set();
                for (const link of document.querySelectorAll('a[href*="Attraction_Review"], a[href*="/Attraction_"]')) {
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
                return items.slice(0, 60);
            }
            """
        )
    except Exception:
        return []

    attractions = []
    for raw_item in raw_items:
        url = raw_item.get("property_url")
        match = re.search(r"-d(\d+)-", str(url or ""))
        source_id = match.group(1) if match else None
        attractions.append(
            {
                "tripadvisor_attraction_id": source_id,
                "name": text_value(raw_item.get("name")),
                "property_url": url,
                "description_summary": text_value(raw_item.get("description_summary")),
                "raw": raw_item,
            }
        )
    attractions = dedupe_attractions(attractions)
    if attractions:
        print(f"Tripadvisor visible HTML fallback found {len(attractions)} attractions.")
    else:
        debug = await collect_page_debug(
            page,
            {
                "attraction_review_links": 'a[href*="Attraction_Review"]',
                "attraction_links": 'a[href*="/Attraction_"]',
                "all_links": "a",
            },
        )
        print(
            "Tripadvisor visible Things To Do fallback found 0 attractions. "
            f"Page title: {debug.get('title')!r}; restricted: {debug.get('looks_restricted')}"
        )
        save_tripadvisor_attraction_debug("visible_fallback_no_attractions", debug)
    return attractions


def request_contains_attraction_product(item: Any) -> bool:
    if not isinstance(item, dict):
        return False
    variables = item.get("variables") or {}
    text = str(variables)
    return (
        "AttractionProductsFusion" in text
        and "attraction_product" in text
        and "request" in variables
    )


def attraction_request_items(body: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [item for item in body if request_contains_attraction_product(item)]


def update_attraction_request_body(
    body: list[dict[str, Any]],
    update_token: Any = None,
) -> list[dict[str, Any]]:
    request_items = attraction_request_items(body)
    page_body = deepcopy(request_items or body)

    for item in page_body:
        if not isinstance(item, dict):
            continue
        variables = item.setdefault("variables", {})
        request_data = variables.setdefault("request", {})
        route_parameters = request_data.setdefault("routeParameters", {})
        commerce = variables.setdefault("commerce", {}).setdefault(
            "attractionCommerce",
            {},
        )

        route_parameters["geoId"] = TRIPADVISOR_GEO_ID
        route_parameters["contentType"] = "attraction_product"
        route_parameters["webVariant"] = "AttractionProductsFusion"
        request_data["updateToken"] = update_token
        commerce["startDate"] = CHECKIN
        commerce["endDate"] = CHECKOUT
        commerce["setByUser"] = True
        commerce["pax"] = [{"ageBand": "ADULT", "count": ADULTS}]
        variables["currency"] = variables.get("currency") or "USD"
        variables["unitLength"] = variables.get("unitLength") or "MILES"
        variables["debug"] = False
        variables["polling"] = False

    return page_body


def first_update_token(value: Any) -> Any:
    if isinstance(value, dict):
        for key in ["updateToken", "nextToken", "nextPageToken", "cursor"]:
            token = value.get(key)
            if token not in (None, "", [], {}):
                return token
        for child in value.values():
            token = first_update_token(child)
            if token not in (None, "", [], {}):
                return token
    elif isinstance(value, list):
        for child in value:
            token = first_update_token(child)
            if token not in (None, "", [], {}):
                return token
    return None


def extract_tripadvisor_attractions(payload: Any) -> list[dict[str, Any]]:
    parsed_attractions = []
    seen_ids = set()

    for candidate in find_attraction_candidates(payload):
        attraction = parse_tripadvisor_attraction(candidate)
        attraction_id = attraction.get("tripadvisor_attraction_id")
        name = attraction.get("name")
        if not attraction_id and not name:
            continue
        key = attraction_id or (
            f"{name}|{attraction.get('latitude')}|{attraction.get('longitude')}"
        )
        if key in seen_ids:
            continue
        seen_ids.add(key)
        parsed_attractions.append(attraction)

    return parsed_attractions


def dedupe_attractions(attractions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for attraction in attractions:
        key = attraction.get("tripadvisor_attraction_id") or (
            f"{attraction.get('name')}|"
            f"{attraction.get('latitude')}|"
            f"{attraction.get('longitude')}"
        )
        if key and key not in unique:
            unique[key] = attraction
    return list(unique.values())


async def scrape_tripadvisor_attractions(
    context: BrowserContext,
) -> list[dict[str, Any]]:
    page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING TRIPADVISOR THINGS TO DO")
        print("=" * 60)
        print(f"Tripadvisor attractions URL: {TRIPADVISOR_ATTRACTIONS_URL}")
        print(f"Start date: {CHECKIN}")
        print(f"End date: {CHECKOUT}")
        print(f"Geo ID: {TRIPADVISOR_GEO_ID}")
        print()

        captured_request = await wait_for_tripadvisor_attraction_request(page)
        if captured_request is None:
            print("No Tripadvisor attractions API request was captured.")
            return await extract_visible_tripadvisor_attractions(page)

        original_body = parse_request_body(captured_request)
        if not isinstance(original_body, list) or not original_body:
            print("Could not parse the captured Tripadvisor attractions request body.")
            return []

        endpoint_url = captured_request.url
        headers = await build_tripadvisor_headers(captured_request)
        all_attractions: dict[str, dict[str, Any]] = {}
        update_token = None
        seen_tokens = set()

        for page_number in range(MAX_TRIPADVISOR_ATTRACTION_PAGES):
            page_body = update_attraction_request_body(original_body, update_token)

            try:
                payload = await fetch_tripadvisor_graphql(
                    page=page,
                    endpoint_url=endpoint_url,
                    headers=headers,
                    body=page_body,
                )
            except Exception as error:
                print(f"Tripadvisor attractions page {page_number + 1} failed: {error}")
                break

            attractions = extract_tripadvisor_attractions(payload)
            if not attractions:
                print(f"Tripadvisor attractions page {page_number + 1}: no products returned.")
                break

            added = 0
            for attraction in attractions:
                key = attraction.get("tripadvisor_attraction_id") or (
                    f"{attraction.get('name')}|"
                    f"{attraction.get('latitude')}|"
                    f"{attraction.get('longitude')}"
                )
                if key not in all_attractions:
                    all_attractions[key] = attraction
                    added += 1

            print(
                f"Tripadvisor attractions page {page_number + 1:>3} | "
                f"received {len(attractions):>2} | new {added:>2} | "
                f"total unique {len(all_attractions)}"
            )

            next_token = first_update_token(payload)
            if not next_token or next_token in seen_tokens or added == 0:
                break
            seen_tokens.add(next_token)
            update_token = next_token
            await page.wait_for_timeout(1200)

        return list(all_attractions.values())
    finally:
        await page.close()
