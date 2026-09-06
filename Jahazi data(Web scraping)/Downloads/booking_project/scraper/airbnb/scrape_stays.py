"""Airbnb stay scraper."""

import asyncio
import json
from datetime import datetime
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import AIRBNB_STAYS_URL, JSON_DIR, MAX_AIRBNB_STAY_PAGES
from scraper.airbnb.parser import find_airbnb_stay_candidates, parse_airbnb_stay
from utils.browser_helpers import accept_cookies, parse_request_body


DEBUG_DIR = JSON_DIR / "airbnb" / "debug"


def save_airbnb_debug(name: str, payload: Any) -> None:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = DEBUG_DIR / f"airbnb_{name}_{timestamp}.json"
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"Saved Airbnb debug payload: {path}")


def is_airbnb_stay_request(request: Request) -> bool:
    if "/api/v3/" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, dict):
        return False
    text = f"{request.url}\n{body}".lower()
    return any(
        signal in text
        for signal in [
            "locationcontextplacesquery",
            "stayssearch",
            "explore",
            "mapsearch",
        ]
    )


async def wait_for_airbnb_stay_request(page: Page) -> Request | None:
    captured_request = None
    request_found = asyncio.Event()
    candidate_requests: list[Request] = []

    async def request_handler(request: Request) -> None:
        nonlocal captured_request
        if "/api/v3/" in request.url and request.method == "POST":
            candidate_requests.append(request)
        if captured_request is None and is_airbnb_stay_request(request):
            captured_request = request
            request_found.set()
            print("Captured the browser-generated Airbnb stays API request.")

    async def response_handler(response) -> None:
        nonlocal captured_request
        if captured_request is not None:
            return
        request = response.request
        if "/api/v3/" not in request.url or request.method != "POST":
            return
        try:
            payload = await response.json()
        except Exception:
            return
        stays = extract_airbnb_stays(payload)
        if stays:
            captured_request = request
            request_found.set()
            print(
                "Captured Airbnb stays API request from response "
                f"({len(stays)} listing-like records)."
            )

    page.on("request", request_handler)
    page.on("response", response_handler)
    try:
        await page.goto(AIRBNB_STAYS_URL, wait_until="domcontentloaded", timeout=120_000)
        await accept_cookies(page)

        print()
        print("Airbnb stays page opened.")
        print("Complete any normal verification shown by Airbnb.")
        print("Wait until stay cards or map pins appear.")
        print()

        for attempt in range(5):
            if request_found.is_set():
                break
            await page.wait_for_timeout(5000)
            try:
                await page.evaluate(
                    'window.scrollTo({top: document.body.scrollHeight, behavior: "smooth"})'
                )
            except Exception:
                pass
            print(
                "Still waiting for an Airbnb stays API request "
                f"after browser nudge {attempt + 1}/5..."
            )

        try:
            await asyncio.wait_for(request_found.wait(), timeout=90)
        except asyncio.TimeoutError:
            pass

        if captured_request is None and candidate_requests:
            save_airbnb_debug(
                "stay_request_not_matched",
                {
                    "candidate_count": len(candidate_requests),
                    "last_url": candidate_requests[-1].url,
                    "last_body": parse_request_body(candidate_requests[-1]),
                },
            )
        return captured_request
    finally:
        try:
            page.remove_listener("request", request_handler)
        except Exception:
            pass
        try:
            page.remove_listener("response", response_handler)
        except Exception:
            pass


async def fetch_airbnb_graphql(
    page: Page,
    endpoint_url: str,
    headers: dict[str, str],
    body: dict[str, Any],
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
            f"Airbnb API request failed: {result.get('status')} {result.get('statusText')}"
        )
    return result.get("data")


async def build_airbnb_headers(request: Request) -> dict[str, str]:
    original_headers = await request.all_headers()
    allowed_prefixes = ("x-airbnb-", "x-client-", "x-csrf")
    allowed_names = {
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
    headers = {}
    for name, value in original_headers.items():
        lower_name = name.lower()
        if lower_name in allowed_names or lower_name.startswith(allowed_prefixes):
            headers[lower_name] = value
    headers["accept"] = "*/*"
    headers["content-type"] = "application/json"
    headers.setdefault("x-airbnb-graphql-platform", "web")
    headers.setdefault("x-airbnb-graphql-platform-client", "minimalist-niobe")
    headers.setdefault("x-csrf-without-token", "1")
    return headers


def update_airbnb_pagination(body: dict[str, Any], page_number: int) -> dict[str, Any]:
    page_body = json.loads(json.dumps(body))
    variables = page_body.setdefault("variables", {})
    input_data = variables.setdefault("input", {})
    for key in ["itemsOffset", "paginationOffset", "offset"]:
        if key in input_data:
            input_data[key] = page_number * 20
    for key in ["itemsPerGrid", "itemsPerPage", "limit"]:
        if key in input_data:
            input_data[key] = 20
    return page_body


def extract_airbnb_stays(payload: Any) -> list[dict[str, Any]]:
    parsed_stays = []
    seen_ids = set()

    for candidate in find_airbnb_stay_candidates(payload):
        stay = parse_airbnb_stay(candidate)
        listing_id = stay.get("airbnb_listing_id")
        name = stay.get("name")
        if not listing_id and not name:
            continue
        key = listing_id or f"{name}|{stay.get('latitude')}|{stay.get('longitude')}"
        if key in seen_ids:
            continue
        seen_ids.add(key)
        parsed_stays.append(stay)

    return parsed_stays


def merge_airbnb_stay(base: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in detail.items():
        if key == "raw":
            if value not in (None, "", [], {}):
                merged["detail_raw"] = value
            continue
        if value not in (None, "", [], {}) and merged.get(key) in (None, "", [], {}):
            merged[key] = value
        elif key in {"gallery_photo_urls"} and value:
            current = merged.get(key) or []
            merged[key] = list(dict.fromkeys([*current, *value]))
        elif key in {"full_facilities", "property_badges"} and value:
            current = str(merged.get(key) or "").strip()
            extra = str(value).strip()
            if extra and extra not in current:
                merged[key] = "; ".join([part for part in [current, extra] if part])
    return merged


async def extract_visible_airbnb_detail(page: Page) -> dict[str, Any]:
    try:
        return await page.evaluate(
            """
            () => {
                const text = (el) => (el?.innerText || el?.textContent || '').trim();
                const unique = (values) => [...new Set(values.map(v => (v || '').trim()).filter(Boolean))];
                const amenities = [];
                for (const selector of [
                    '[data-testid*="amenity"]',
                    '[data-section-id*="AMENITIES"] li',
                    'button[aria-label*="amenit"]',
                    'div[aria-label*="amenit"] li'
                ]) {
                    for (const el of document.querySelectorAll(selector)) {
                        const value = text(el);
                        if (value && value.length < 120) amenities.push(value);
                    }
                }
                const images = [];
                for (const img of document.querySelectorAll('img[src]')) {
                    const src = img.getAttribute('src');
                    if (src && /photo|picture|image|muscache|\\.jpg|\\.webp|\\.png/i.test(src)) {
                        images.push(src);
                    }
                }
                const description = text(document.querySelector('[data-section-id*="DESCRIPTION"]')) || null;
                return {
                    description,
                    full_facilities: unique(amenities).join('; '),
                    gallery_photo_urls: unique(images).slice(0, 20)
                };
            }
            """
        )
    except Exception:
        return {}


async def enrich_airbnb_stay_details(page: Page, stay: dict[str, Any]) -> dict[str, Any]:
    url = stay.get("property_url")
    if not url:
        return stay

    detail_payloads: list[Any] = []

    async def response_handler(response) -> None:
        request = response.request
        if "/api/v3/" not in request.url or request.method != "POST":
            return
        try:
            payload = await response.json()
        except Exception:
            return
        text = str(payload).lower()
        if any(signal in text for signal in ["amenit", "description", "listing", "room"]):
            detail_payloads.append(payload)

    page.on("response", response_handler)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        await accept_cookies(page)
        await page.wait_for_timeout(4000)
        try:
            for selector in [
                'button:has-text("Show all amenities")',
                'button:has-text("amenities")',
                'button:has-text("Show more")',
            ]:
                button = page.locator(selector).first
                if await button.is_visible(timeout=1000):
                    await button.click()
                    await page.wait_for_timeout(2000)
                    break
        except Exception:
            pass

        enriched = dict(stay)
        for payload in detail_payloads[:5]:
            for candidate in extract_airbnb_stays(payload):
                if (
                    candidate.get("airbnb_listing_id") == stay.get("airbnb_listing_id")
                    or candidate.get("name") == stay.get("name")
                ):
                    enriched = merge_airbnb_stay(enriched, candidate)

        visible_detail = await extract_visible_airbnb_detail(page)
        enriched = merge_airbnb_stay(enriched, visible_detail)
        return enriched
    finally:
        try:
            page.remove_listener("response", response_handler)
        except Exception:
            pass


async def scrape_airbnb_stays(context: BrowserContext) -> list[dict[str, Any]]:
    page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING AIRBNB STAYS")
        print("=" * 60)
        print(f"Airbnb stays URL: {AIRBNB_STAYS_URL}")
        print()

        captured_request = await wait_for_airbnb_stay_request(page)
        if captured_request is None:
            print("No Airbnb stays API request was captured.")
            return []

        original_body = parse_request_body(captured_request)
        if not isinstance(original_body, dict):
            print("Could not parse the captured Airbnb request body.")
            return []

        endpoint_url = captured_request.url
        headers = await build_airbnb_headers(captured_request)
        all_stays: dict[str, dict[str, Any]] = {}

        for page_number in range(MAX_AIRBNB_STAY_PAGES):
            page_body = update_airbnb_pagination(original_body, page_number)
            try:
                payload = await fetch_airbnb_graphql(
                    page=page,
                    endpoint_url=endpoint_url,
                    headers=headers,
                    body=page_body,
                )
            except Exception as error:
                print(f"Airbnb stays page {page_number + 1} failed: {error}")
                break

            stays = extract_airbnb_stays(payload)
            if not stays:
                stays = extract_airbnb_stays(page_body)
                if stays:
                    print(
                        f"Airbnb stays page {page_number + 1}: "
                        "using listing IDs from request fallback."
                    )
            if not stays:
                print(f"Airbnb stays page {page_number + 1}: no stays returned.")
                if page_number == 0:
                    save_airbnb_debug(
                        "stay_payload_no_stays",
                        {"body": page_body, "payload": payload},
                    )
                break

            added = 0
            for stay in stays:
                key = stay.get("airbnb_listing_id") or (
                    f"{stay.get('name')}|{stay.get('latitude')}|{stay.get('longitude')}"
                )
                if key not in all_stays:
                    all_stays[key] = stay
                    added += 1

            print(
                f"Airbnb stays page {page_number + 1:>3} | "
                f"received {len(stays):>2} | new {added:>2} | "
                f"total unique {len(all_stays)}"
            )
            if added == 0:
                break
            await page.wait_for_timeout(1200)

        stays = list(all_stays.values())
        if stays:
            print()
            print("Enriching Airbnb stays from listing detail pages...")
        enriched_stays = []
        for index, stay in enumerate(stays, start=1):
            print(f"  Airbnb detail [{index}/{len(stays)}] {stay.get('name') or stay.get('airbnb_listing_id')}")
            try:
                enriched_stays.append(await enrich_airbnb_stay_details(page, stay))
            except Exception as error:
                print(f"  Airbnb detail failed: {error}")
                enriched_stays.append(stay)
            await page.wait_for_timeout(1000)

        return enriched_stays
    finally:
        await page.close()
