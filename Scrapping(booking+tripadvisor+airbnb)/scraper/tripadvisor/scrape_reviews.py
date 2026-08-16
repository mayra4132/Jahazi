"""Tripadvisor review scraper."""

import asyncio
import json
from copy import deepcopy
from datetime import datetime
from typing import Any

from playwright.async_api import BrowserContext, Page, Request

from config.configuration import JSON_DIR, MAX_REVIEW_PAGES_PER_HOTEL, REVIEWS_PER_PAGE
from utils.browser_helpers import accept_cookies, collect_page_debug, parse_request_body
from scraper.booking.scrape_reviews import find_review_items as find_generic_review_items
from scraper.tripadvisor.parser import (
    first_recursive_value,
    numeric_value,
    text_value,
)
from scraper.tripadvisor.scrape_places import (
    build_tripadvisor_headers,
    fetch_tripadvisor_graphql,
    is_tripadvisor_access_restricted,
)
from normalizers.table_builder import (
    tripadvisor_attraction_place_id,
    tripadvisor_attraction_place_source_id,
    tripadvisor_attraction_source_id,
    tripadvisor_place_id,
    tripadvisor_place_source_id,
    tripadvisor_restaurant_place_id,
    tripadvisor_restaurant_place_source_id,
    tripadvisor_restaurant_source_id,
    tripadvisor_source_place_id,
)
from utils.helpers import first_nonempty, stable_review_id


DEBUG_DIR = JSON_DIR / "tripadvisor" / "debug"


def save_tripadvisor_debug(name: str, payload: Any) -> None:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = DEBUG_DIR / f"tripadvisor_{name}_{timestamp}.json"
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"  Saved Tripadvisor debug payload: {path}")


def tripadvisor_review_target(place: dict[str, Any], place_kind: str) -> dict[str, Any]:
    if place_kind == "hotel":
        source_place_id = tripadvisor_source_place_id(place)
        place_id = tripadvisor_place_id(source_place_id)
        place_source_id = tripadvisor_place_source_id(source_place_id)
    elif place_kind == "restaurant":
        source_place_id = tripadvisor_restaurant_source_id(place)
        place_id = tripadvisor_restaurant_place_id(source_place_id)
        place_source_id = tripadvisor_restaurant_place_source_id(source_place_id)
    else:
        source_place_id = tripadvisor_attraction_source_id(place)
        place_id = tripadvisor_attraction_place_id(source_place_id)
        place_source_id = tripadvisor_attraction_place_source_id(source_place_id)

    return {
        "source": "tripadvisor",
        "place_kind": place_kind,
        "source_place_id": source_place_id,
        "place_id": place_id,
        "place_source_id": place_source_id,
        "name": place.get("name"),
        "property_url": place.get("property_url"),
    }


def tripadvisor_review_place_source_ids(
    hotels: list[dict[str, Any]] | None = None,
    restaurants: list[dict[str, Any]] | None = None,
    attractions: list[dict[str, Any]] | None = None,
) -> list[str]:
    targets = []
    for hotel in hotels or []:
        targets.append(tripadvisor_review_target(hotel, "hotel")["place_source_id"])
    for restaurant in restaurants or []:
        targets.append(
            tripadvisor_review_target(restaurant, "restaurant")["place_source_id"]
        )
    for attraction in attractions or []:
        targets.append(
            tripadvisor_review_target(attraction, "attraction")["place_source_id"]
        )
    return targets


def is_tripadvisor_review_request(request: Request) -> bool:
    if "/data/graphql/ids" not in request.url or request.method != "POST":
        return False
    body = parse_request_body(request)
    if not isinstance(body, list) or not body:
        return False
    body_text = str(body).lower()
    if "events" in body_text and "review" not in body_text:
        return False
    return any(
        signal in body_text
        for signal in [
            "review",
            "reviews",
            "locationreview",
            "userreview",
            "reviewlist",
        ]
    )


def looks_like_tripadvisor_review(item: dict[str, Any]) -> bool:
    key_text = " ".join(item.keys()).lower()
    value_text = str(item).lower()
    has_review_identity = any(
        signal in key_text
        for signal in [
            "reviewid",
            "review_id",
            "published",
            "tripdate",
            "traveldate",
            "helpfulvotes",
            "managementresponse",
            "ownerresponse",
        ]
    )
    has_review_content = any(
        signal in key_text
        for signal in ["reviewtext", "review", "text", "body", "title", "headline"]
    )
    has_reviewer_or_rating = any(
        signal in key_text
        for signal in [
            "userprofile",
            "reviewer",
            "username",
            "displayname",
            "rating",
            "bubblerating",
        ]
    )
    if has_review_identity and has_review_content:
        return True
    if has_review_content and has_reviewer_or_rating and "hotel" not in key_text:
        return True
    return (
        "tripadvisor" in value_text
        and "review" in value_text
        and has_reviewer_or_rating
        and len(value_text) > 120
    )


def find_tripadvisor_review_items(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, list):
        dict_items = [item for item in value if isinstance(item, dict)]
        review_items = [
            item for item in dict_items if looks_like_tripadvisor_review(item)
        ]
        if review_items:
            return review_items
        for item in value:
            found.extend(find_tripadvisor_review_items(item))
    elif isinstance(value, dict):
        for child in value.values():
            found.extend(find_tripadvisor_review_items(child))
    return found


def extract_tripadvisor_reviews_from_payload(payload: Any) -> list[dict[str, Any]]:
    reviews = find_tripadvisor_review_items(payload)
    if reviews:
        return reviews
    return find_generic_review_items(payload)


async def wait_for_tripadvisor_review_request(
    page: Page,
    target: dict[str, Any],
) -> Request | None:
    captured_request = None
    request_found = asyncio.Event()
    candidate_requests: list[Request] = []

    async def request_handler(request: Request) -> None:
        nonlocal captured_request
        if "/data/graphql/ids" in request.url and request.method == "POST":
            candidate_requests.append(request)
        if captured_request is None and is_tripadvisor_review_request(request):
            captured_request = request
            request_found.set()
            print("  Captured Tripadvisor review API request.")

    async def response_handler(response) -> None:
        nonlocal captured_request
        if captured_request is not None:
            return
        request = response.request
        if "/data/graphql/ids" not in request.url or request.method != "POST":
            return
        try:
            payload = await response.json()
        except Exception:
            return
        reviews = extract_tripadvisor_reviews_from_payload(payload)
        if reviews:
            captured_request = request
            request_found.set()
            print(
                "  Captured Tripadvisor review API request from response "
                f"({len(reviews)} review-like records)."
            )

    url = target.get("property_url")
    if not url:
        return None

    page.on("request", request_handler)
    page.on("response", response_handler)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        await accept_cookies(page)
        if await is_tripadvisor_access_restricted(page):
            print("  Tripadvisor access is temporarily restricted. Skipping reviews for this place.")
            return None
        await page.wait_for_timeout(3000)

        for selector in [
            '[data-tab="TABS_REVIEWS"]',
            '[data-test-target*="review"]',
            'a[href*="Reviews"]',
            'button:has-text("Reviews")',
            'button:has-text("Read reviews")',
            'button:has-text("See all reviews")',
            'button:has-text("All reviews")',
            'a:has-text("Reviews")',
        ]:
            try:
                target_element = page.locator(selector).first
                if await target_element.is_visible(timeout=1000):
                    await target_element.click()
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
            await asyncio.wait_for(request_found.wait(), timeout=10)
        except asyncio.TimeoutError:
            pass
        if captured_request is None and candidate_requests:
            print(
                "  Tripadvisor sent GraphQL requests, but none clearly returned "
                "reviews. Saving the last request body for inspection."
            )
            save_tripadvisor_debug(
                "review_request_not_matched",
                {
                    "target": target,
                    "candidate_count": len(candidate_requests),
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


def update_tripadvisor_review_pagination(value: Any, offset: int) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            lower_key = key.lower()
            if lower_key in {"offset", "skip"}:
                value[key] = offset
            elif lower_key in {"limit", "first", "count"}:
                value[key] = REVIEWS_PER_PAGE
            elif lower_key in {"page", "pagenumber"}:
                value[key] = (offset // REVIEWS_PER_PAGE) + 1
            else:
                update_tripadvisor_review_pagination(child, offset)
    elif isinstance(value, list):
        for child in value:
            update_tripadvisor_review_pagination(child, offset)


def normalize_tripadvisor_review(
    raw_review: dict[str, Any],
    target: dict[str, Any],
) -> dict[str, Any]:
    response = first_nonempty(
        first_recursive_value(
            raw_review,
            {"managementResponse", "ownerResponse", "response", "providerResponse"},
        ),
        {},
    )
    if not isinstance(response, dict):
        response = {"text": response}

    review = {
        "source": "tripadvisor",
        "place_kind": target.get("place_kind"),
        "source_place_id": target.get("source_place_id"),
        "place_id": target.get("place_id"),
        "place_source_id": target.get("place_source_id"),
        "review_id": first_nonempty(
            raw_review.get("reviewId"),
            raw_review.get("review_id"),
            raw_review.get("id"),
            first_recursive_value(raw_review, {"reviewId", "review_id"}),
        ),
        "reviewer_id": first_nonempty(
            first_recursive_value(raw_review, {"userId", "memberId", "reviewerId"}),
            None,
        ),
        "reviewer_name": first_nonempty(
            text_value(raw_review.get("userProfile")),
            text_value(raw_review.get("reviewer")),
            text_value(raw_review.get("user")),
            text_value(raw_review.get("author")),
            text_value(first_recursive_value(raw_review, {"username", "displayName"})),
        ),
        "reviewer_country": text_value(
            first_recursive_value(raw_review, {"hometown", "country", "userLocation"})
        ),
        "review_score": first_nonempty(
            numeric_value(raw_review.get("rating")),
            numeric_value(raw_review.get("bubbleRating")),
            numeric_value(first_recursive_value(raw_review, {"rating", "bubbleRating"})),
        ),
        "review_title": first_nonempty(
            text_value(raw_review.get("title")),
            text_value(raw_review.get("headline")),
        ),
        "positive_text": None,
        "negative_text": None,
        "review_text": first_nonempty(
            text_value(raw_review.get("text")),
            text_value(raw_review.get("reviewText")),
            text_value(raw_review.get("body")),
            text_value(first_recursive_value(raw_review, {"text", "reviewText", "body"})),
        ),
        "review_date": first_nonempty(
            text_value(raw_review.get("publishedDate")),
            text_value(raw_review.get("createdDate")),
            text_value(raw_review.get("date")),
            text_value(first_recursive_value(raw_review, {"publishedDate", "createdDate", "date"})),
        ),
        "stayed_date": first_nonempty(
            text_value(raw_review.get("tripDate")),
            text_value(raw_review.get("travelDate")),
            text_value(first_recursive_value(raw_review, {"tripDate", "travelDate"})),
        ),
        "room_name": None,
        "language": text_value(
            first_recursive_value(raw_review, {"language", "languageCode"})
        ),
        "response_id": first_nonempty(
            response.get("id"),
            response.get("responseId"),
        ),
        "response_text": first_nonempty(
            text_value(response.get("text")),
            text_value(response.get("responseText")),
            text_value(response.get("body")),
        ),
        "response_date": first_nonempty(
            text_value(response.get("date")),
            text_value(response.get("publishedDate")),
            text_value(response.get("createdDate")),
        ),
        "responder_name": text_value(
            first_recursive_value(response, {"responderName", "displayName", "name"})
        ),
        "responder_role": text_value(
            first_recursive_value(response, {"responderRole", "role"})
        ),
    }

    if review["review_id"] in (None, ""):
        review["review_id"] = stable_review_id(review)
    return review


async def extract_visible_tripadvisor_reviews(
    page: Page,
    target: dict[str, Any],
) -> list[dict[str, Any]]:
    try:
        raw_reviews = await page.evaluate(
            """
            () => {
                const text = (el) => (el?.innerText || el?.textContent || '').trim();
                const selectors = [
                    '[data-test-target*="review"]',
                    '[data-automation*="review"]',
                    '[class*="review"]'
                ];
                const cards = [];
                for (const selector of selectors) {
                    for (const el of document.querySelectorAll(selector)) {
                        const value = text(el);
                        if (value && value.length > 80 && value.length < 5000) {
                            cards.push({text: value});
                        }
                    }
                }
                return cards.slice(0, 30);
            }
            """
        )
    except Exception:
        return []

    reviews = []
    seen = set()
    for raw_review in raw_reviews:
        review = normalize_tripadvisor_review(raw_review, target)
        key = stable_review_id(review)
        if key not in seen and review.get("review_text"):
            seen.add(key)
            reviews.append(review)
    if reviews:
        print(f"  Tripadvisor visible review fallback found {len(reviews)} reviews.")
    else:
        debug = await collect_page_debug(
            page,
            {
                "review_targets": '[data-test-target*="review"]',
                "review_automation": '[data-automation*="review"]',
                "review_class": '[class*="review"]',
                "review_links": 'a[href*="Review"]',
            },
        )
        print(
            "  Tripadvisor visible review fallback found 0 reviews. "
            f"Page title: {debug.get('title')!r}; restricted: {debug.get('looks_restricted')}"
        )
        save_tripadvisor_debug(
            "visible_review_fallback_no_reviews",
            {
                "target": target,
                "page": debug,
            },
        )
    return reviews


async def scrape_tripadvisor_reviews_for_target(
    page: Page,
    target: dict[str, Any],
    existing_source_review_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    existing_source_review_ids = existing_source_review_ids or set()
    review_request = await wait_for_tripadvisor_review_request(page, target)
    if review_request is None:
        print("  No Tripadvisor review API request captured. Trying visible page fallback.")
        return await extract_visible_tripadvisor_reviews(page, target)

    original_body = parse_request_body(review_request)
    if not isinstance(original_body, list) or not original_body:
        return await extract_visible_tripadvisor_reviews(page, target)

    endpoint_url = review_request.url
    headers = await build_tripadvisor_headers(review_request)
    reviews: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    no_new_pages = 0

    for page_number in range(MAX_REVIEW_PAGES_PER_HOTEL):
        offset = page_number * REVIEWS_PER_PAGE
        page_body = deepcopy(original_body)
        update_tripadvisor_review_pagination(page_body, offset)

        try:
            payload = await fetch_tripadvisor_graphql(
                page=page,
                endpoint_url=endpoint_url,
                headers=headers,
                body=page_body,
            )
        except Exception as error:
            print(f"  Tripadvisor review page {page_number + 1} failed: {error}")
            break

        raw_reviews = extract_tripadvisor_reviews_from_payload(payload)
        if not raw_reviews:
            print(f"  Tripadvisor review page {page_number + 1}: 0 reviews")
            if page_number == 0:
                save_tripadvisor_debug(
                    "review_payload_no_reviews",
                    {
                        "target": target,
                        "body": page_body,
                        "payload": payload,
                    },
                )
            break

        added = 0
        existing_encountered = False
        for raw_review in raw_reviews:
            review = normalize_tripadvisor_review(raw_review, target)
            source_review_id = stable_review_id(review)
            if source_review_id in existing_source_review_ids:
                existing_encountered = True
                continue
            if source_review_id not in seen_keys:
                seen_keys.add(source_review_id)
                reviews.append(review)
                added += 1

        print(
            f"  Tripadvisor review page {page_number + 1}: "
            f"received {len(raw_reviews)}, new {added}, total {len(reviews)}"
        )
        if existing_encountered:
            print("  Existing Tripadvisor review reached. Stopping newer-only collection.")
            break
        no_new_pages = no_new_pages + 1 if added == 0 else 0
        if no_new_pages >= 2 or len(raw_reviews) < REVIEWS_PER_PAGE:
            break
        await page.wait_for_timeout(800)

    return reviews


async def scrape_tripadvisor_reviews(
    context: BrowserContext,
    hotels: list[dict[str, Any]] | None = None,
    restaurants: list[dict[str, Any]] | None = None,
    attractions: list[dict[str, Any]] | None = None,
    existing_review_ids_by_place_source: dict[str, set[str]] | None = None,
) -> list[dict[str, Any]]:
    existing_review_ids_by_place_source = existing_review_ids_by_place_source or {}
    targets = []
    targets.extend(tripadvisor_review_target(hotel, "hotel") for hotel in hotels or [])
    targets.extend(
        tripadvisor_review_target(restaurant, "restaurant")
        for restaurant in restaurants or []
    )
    targets.extend(
        tripadvisor_review_target(attraction, "attraction")
        for attraction in attractions or []
    )
    targets = [target for target in targets if target.get("property_url")]

    all_reviews: list[dict[str, Any]] = []
    review_page = await context.new_page()
    try:
        print()
        print("=" * 60)
        print("COLLECTING TRIPADVISOR REVIEWS")
        print("=" * 60)
        print(f"Tripadvisor places with URLs: {len(targets)}")
        for index, target in enumerate(targets, start=1):
            print(f"[{index}/{len(targets)}] {target.get('name') or target.get('source_place_id')}")
            reviews = await scrape_tripadvisor_reviews_for_target(
                review_page,
                target,
                existing_review_ids_by_place_source.get(
                    target.get("place_source_id"),
                    set(),
                ),
            )
            all_reviews.extend(reviews)
            print(f"  Tripadvisor reviews collected for this place: {len(reviews)}")
            await review_page.wait_for_timeout(1200)
    finally:
        await review_page.close()

    print(f"Tripadvisor reviews total collected: {len(all_reviews)}")
    return all_reviews
