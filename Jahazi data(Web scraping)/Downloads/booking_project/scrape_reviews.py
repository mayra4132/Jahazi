"""Airbnb review scraper."""

import asyncio
import json
from copy import deepcopy
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import MAX_REVIEW_PAGES_PER_HOTEL, REVIEWS_PER_PAGE
from scraper.airbnb.parser import parse_airbnb_review
from scraper.airbnb.scrape_stays import (
    build_airbnb_headers,
    fetch_airbnb_graphql,
    save_airbnb_debug,
)
from utils.browser_helpers import accept_cookies, parse_request_body
from scraper.tripadvisor.parser import first_recursive_value
from normalizers.table_builder import (
    airbnb_place_id,
    airbnb_place_source_id,
    airbnb_source_place_id,
)
from utils.helpers import first_nonempty, stable_review_id


def airbnb_review_target(stay: dict[str, Any]) -> dict[str, Any]:
    source_place_id = airbnb_source_place_id(stay)
    return {
        "source": "airbnb",
        "place_kind": "stay",
        "source_place_id": source_place_id,
        "place_id": airbnb_place_id(source_place_id),
        "place_source_id": airbnb_place_source_id(source_place_id),
        "name": stay.get("name"),
        "property_url": stay.get("property_url"),
    }


def airbnb_review_place_source_ids(stays: list[dict[str, Any]] | None = None) -> list[str]:
    return [
        airbnb_review_target(stay)["place_source_id"]
        for stay in stays or []
    ]


def is_airbnb_review_request(request: Request) -> bool:
    if "/api/v3/" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, dict):
        return False
    operation_name = str(body.get("operationName") or "").lower()
    if operation_name in {"stayspdpsections", "pdpsections"}:
        return False
    text = f"{request.url}\n{body}".lower()
    return any(
        signal in text
        for signal in [
            "pdpreviews",
            "stayspdpreviews",
            "guestreviews",
            "reviewsquery",
            "reviewsperpage",
            "reviewsoffset",
            "reviewspagination",
        ]
    )


def looks_like_airbnb_review(item: dict[str, Any]) -> bool:
    key_text = " ".join(item.keys()).lower()
    has_text = any(
        signal in key_text
        for signal in ["comments", "comment", "localizedreview", "reviewtext", "text"]
    )
    has_reviewer = any(
        signal in key_text
        for signal in ["reviewer", "author", "user", "firstname", "displayname"]
    )
    has_date_or_rating = any(
        signal in key_text
        for signal in ["createdat", "created_at", "localizeddate", "rating"]
    )
    return has_text and (has_reviewer or has_date_or_rating)


def find_airbnb_review_items(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, list):
        dict_items = [item for item in value if isinstance(item, dict)]
        review_items = [item for item in dict_items if looks_like_airbnb_review(item)]
        if review_items:
            return review_items
        for item in value:
            found.extend(find_airbnb_review_items(item))
    elif isinstance(value, dict):
        for child in value.values():
            found.extend(find_airbnb_review_items(child))
    return found


def normalize_airbnb_review(
    raw_review: dict[str, Any],
    target: dict[str, Any],
) -> dict[str, Any]:
    review = parse_airbnb_review(raw_review)
    review.update(
        {
            "source": "airbnb",
            "place_kind": "stay",
            "source_place_id": target.get("source_place_id"),
            "place_id": target.get("place_id"),
            "place_source_id": target.get("place_source_id"),
        }
    )
    if review.get("review_id") in (None, ""):
        review["review_id"] = stable_review_id(review)
    return review


async def wait_for_airbnb_review_request(page: Page, target: dict[str, Any]) -> Request | None:
    captured_request = None
    request_found = asyncio.Event()
    candidate_requests: list[Request] = []

    async def request_handler(request: Request) -> None:
        nonlocal captured_request
        if "/api/v3/" in request.url and request.method == "POST":
            candidate_requests.append(request)
        if captured_request is None and is_airbnb_review_request(request):
            captured_request = request
            request_found.set()
            print("  Captured Airbnb review API request.")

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
        reviews = find_airbnb_review_items(payload)
        if reviews:
            captured_request = request
            request_found.set()
            print(
                "  Captured Airbnb review API request from response "
                f"({len(reviews)} review-like records)."
            )

    url = target.get("property_url")
    if not url:
        return None

    page.on("request", request_handler)
    page.on("response", response_handler)
    try:
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        except Exception as error:
            print(f"  Airbnb review page could not be opened. Skipping this stay: {error}")
            return None
        await accept_cookies(page)
        await page.wait_for_timeout(3000)

        for selector in [
            'button:has-text("Show all reviews")',
            'button:has-text("Read all reviews")',
            'button:has-text("reviews")',
            'button:has-text("Reviews")',
            'a:has-text("reviews")',
            '[data-testid*="review"]',
        ]:
            try:
                button = page.locator(selector).first
                if await button.is_visible(timeout=1000):
                    await button.click()
                    await page.wait_for_timeout(3000)
                    if request_found.is_set():
                        break
            except Exception:
                continue

        for _ in range(4):
            if request_found.is_set():
                break
            await page.evaluate(
                'window.scrollTo({top: document.body.scrollHeight, behavior: "smooth"})'
            )
            await page.wait_for_timeout(2500)

        try:
            await asyncio.wait_for(request_found.wait(), timeout=12)
        except asyncio.TimeoutError:
            pass

        if captured_request is None and candidate_requests:
            save_airbnb_debug(
                "review_request_not_matched",
                {
                    "target": target,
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


def update_airbnb_review_pagination(value: Any, offset: int) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            lower_key = key.lower()
            if lower_key in {"offset", "items_offset", "reviewsoffset", "reviews_offset"}:
                value[key] = offset
            elif lower_key in {"limit", "first", "count", "itemsperpage", "reviewsperpage"}:
                value[key] = REVIEWS_PER_PAGE
            elif lower_key in {"page", "pagenumber"}:
                value[key] = (offset // REVIEWS_PER_PAGE) + 1
            else:
                update_airbnb_review_pagination(child, offset)
    elif isinstance(value, list):
        for child in value:
            update_airbnb_review_pagination(child, offset)


async def extract_visible_airbnb_reviews(
    page: Page,
    target: dict[str, Any],
) -> list[dict[str, Any]]:
    # Airbnb's CSS class names are auto-generated and change on every deploy,
    # so we can't rely on selectors like [data-review-id] or [class*="review"]
    # (Airbnb no longer uses those on the listing page). Instead we anchor on
    # the "X years on Airbnb" text next to each reviewer's name, which is
    # stable human-readable copy, then walk forward through the DOM's text
    # nodes to find that reviewer's comment text.
    try:
        raw_reviews = await page.evaluate(
            """
            () => {
                const nameEls = [...document.querySelectorAll('*')].filter(
                    el => el.children.length === 0 && /years? on Airbnb/.test(el.textContent)
                );
                const results = [];
                for (const nameEl of nameEls) {
                    const name = nameEl.previousElementSibling?.textContent?.trim() || null;
                    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                    let found = false;
                    let reviewText = null;
                    while (walker.nextNode()) {
                        const node = walker.currentNode;
                        if (!found) {
                            if (nameEl.contains(node)) found = true;
                            continue;
                        }
                        const t = node.textContent.trim();
                        if (t.length > 40 && t.length < 3000 && !/years? on Airbnb/.test(t)) {
                            reviewText = t;
                            break;
                        }
                    }
                    if (reviewText) {
                        results.push({ reviewer: name, comments: reviewText });
                    }
                }
                return results.slice(0, 40);
            }
            """
        )
    except Exception:
        return []

    reviews = []
    seen = set()
    for raw_review in raw_reviews:
        review = normalize_airbnb_review(raw_review, target)
        key = stable_review_id(review)
        if key not in seen and review.get("review_text"):
            seen.add(key)
            reviews.append(review)
    return reviews


async def scrape_airbnb_reviews_for_target(
    page: Page,
    target: dict[str, Any],
    existing_source_review_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    existing_source_review_ids = existing_source_review_ids or set()
    review_request = await wait_for_airbnb_review_request(page, target)
    if review_request is None:
        print("  No Airbnb review API request captured. Trying visible page fallback.")
        return await extract_visible_airbnb_reviews(page, target)

    original_body = parse_request_body(review_request)
    if not isinstance(original_body, dict):
        return await extract_visible_airbnb_reviews(page, target)

    endpoint_url = review_request.url
    headers = await build_airbnb_headers(review_request)
    reviews: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    empty_pages = 0

    for page_number in range(MAX_REVIEW_PAGES_PER_HOTEL):
        offset = page_number * REVIEWS_PER_PAGE
        page_body = deepcopy(original_body)
        update_airbnb_review_pagination(page_body, offset)
        try:
            payload = await fetch_airbnb_graphql(
                page=page,
                endpoint_url=endpoint_url,
                headers=headers,
                body=page_body,
            )
        except Exception as error:
            print(f"  Airbnb review page {page_number + 1} failed: {error}")
            break

        raw_reviews = find_airbnb_review_items(payload)
        if not raw_reviews:
            print(f"  Airbnb review page {page_number + 1}: 0 reviews")
            empty_pages += 1
            if page_number == 0:
                save_airbnb_debug(
                    "review_payload_no_reviews",
                    {"target": target, "body": page_body, "payload": payload},
                )
                fallback_reviews = await extract_visible_airbnb_reviews(page, target)
                if fallback_reviews:
                    print(
                        f"  Airbnb visible fallback found {len(fallback_reviews)} reviews."
                    )
                    return fallback_reviews
            if empty_pages >= 2:
                break
            continue

        added = 0
        existing_encountered = False
        for raw_review in raw_reviews:
            review = normalize_airbnb_review(raw_review, target)
            source_review_id = stable_review_id(review)
            if source_review_id in existing_source_review_ids:
                existing_encountered = True
                continue
            if source_review_id not in seen_keys:
                seen_keys.add(source_review_id)
                reviews.append(review)
                added += 1

        print(
            f"  Airbnb review page {page_number + 1}: "
            f"received {len(raw_reviews)}, new {added}, total {len(reviews)}"
        )
        if existing_encountered:
            print("  Existing Airbnb review reached. Stopping newer-only collection.")
            break
        if added == 0 or len(raw_reviews) < REVIEWS_PER_PAGE:
            break
        await page.wait_for_timeout(800)

    return reviews


async def scrape_airbnb_reviews(
    context: BrowserContext,
    stays: list[dict[str, Any]] | None = None,
    existing_review_ids_by_place_source: dict[str, set[str]] | None = None,
) -> list[dict[str, Any]]:
    existing_review_ids_by_place_source = existing_review_ids_by_place_source or {}
    targets = [
        airbnb_review_target(stay)
        for stay in stays or []
        if stay.get("property_url")
    ]
    all_reviews: list[dict[str, Any]] = []
    page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING AIRBNB REVIEWS")
        print("=" * 60)
        print(f"Airbnb stays with URLs: {len(targets)}")
        for index, target in enumerate(targets, start=1):
            print(f"[{index}/{len(targets)}] {target.get('name') or target.get('source_place_id')}")
            try:
                reviews = await scrape_airbnb_reviews_for_target(
                    page,
                    target,
                    existing_review_ids_by_place_source.get(
                        target.get("place_source_id"),
                        set(),
                    ),
                )
            except Exception as error:
                print(f"  Airbnb reviews failed for this stay. Skipping it: {error}")
                reviews = []
            all_reviews.extend(reviews)
            await page.wait_for_timeout(1200)
    finally:
        await page.close()

    return all_reviews
