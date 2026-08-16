"""Airbnb parser helpers."""

from typing import Any

from scraper.tripadvisor.parser import (
    collect_image_urls,
    first_recursive_value,
    numeric_value,
    parse_list_text,
    text_value,
)
from utils.helpers import first_nonempty


def airbnb_url(value: Any) -> str | None:
    text = text_value(value)
    if not text:
        return None
    if text.startswith("http"):
        return text
    if text.startswith("/"):
        return "https://www.airbnb.com" + text
    return None


def looks_like_image_url(url: str) -> bool:
    text = url.lower()
    if "/rooms/" in text or "airbnb.com/s/" in text:
        return False
    return any(
        signal in text
        for signal in [
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            "images",
            "picture",
            "photo",
            "muscache",
        ]
    )


def airbnb_candidate_score(item: dict[str, Any]) -> int:
    keys = set(item)
    key_text = " ".join(keys).lower()
    value_text = str(item).lower()
    score = 0
    if keys & {"listingId", "listing_id", "id", "roomId", "room_id"}:
        score += 2
    if (keys & {"listingId", "listing_id"}) and "coordinate" in keys:
        score += 2
    if keys & {"name", "title", "listingName", "structuredDisplayPrice"}:
        score += 2
    if any(word in key_text for word in ["listing", "room", "stay", "home"]):
        score += 1
    if any(word in key_text for word in ["coordinate", "lat", "lng", "longitude"]):
        score += 1
    if any(word in key_text for word in ["price", "rating", "review", "picture", "photo"]):
        score += 1
    if "airbnb" in value_text or "/rooms/" in value_text:
        score += 1
    return score


def find_airbnb_stay_candidates(data: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if airbnb_candidate_score(value) >= 5:
                candidates.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return candidates


def parse_price(raw_record: dict[str, Any]) -> tuple[Any, str | None]:
    amount = first_nonempty(
        numeric_value(raw_record.get("price")),
        numeric_value(raw_record.get("priceAmount")),
        numeric_value(raw_record.get("amount")),
        numeric_value(first_recursive_value(raw_record, {"amount", "price", "priceAmount"})),
    )
    currency = first_nonempty(
        text_value(raw_record.get("currency")),
        text_value(first_recursive_value(raw_record, {"currency", "currencyCode"})),
    )
    return amount, currency


def parse_airbnb_stay(raw_record: dict[str, Any]) -> dict[str, Any]:
    listing_id = first_nonempty(
        raw_record.get("listingId"),
        raw_record.get("listing_id"),
        raw_record.get("roomId"),
        raw_record.get("room_id"),
        raw_record.get("id"),
        first_recursive_value(raw_record, {"listingId", "listing_id", "roomId", "room_id"}),
    )
    name = first_nonempty(
        text_value(raw_record.get("name")),
        text_value(raw_record.get("title")),
        text_value(raw_record.get("listingName")),
        text_value(first_recursive_value(raw_record, {"name", "title", "listingName"})),
    )
    latitude = first_nonempty(
        numeric_value(raw_record.get("latitude")),
        numeric_value(raw_record.get("lat")),
        numeric_value(first_recursive_value(raw_record, {"latitude", "lat"})),
    )
    longitude = first_nonempty(
        numeric_value(raw_record.get("longitude")),
        numeric_value(raw_record.get("lng")),
        numeric_value(first_recursive_value(raw_record, {"longitude", "lng"})),
    )
    rating = first_nonempty(
        numeric_value(raw_record.get("avgRating")),
        numeric_value(raw_record.get("starRating")),
        numeric_value(raw_record.get("rating")),
        numeric_value(first_recursive_value(raw_record, {"avgRating", "starRating", "rating"})),
    )
    review_count = first_nonempty(
        numeric_value(raw_record.get("reviewsCount")),
        numeric_value(raw_record.get("reviewCount")),
        numeric_value(first_recursive_value(raw_record, {"reviewsCount", "reviewCount"})),
    )
    images = [
        url
        for url in collect_image_urls(raw_record, limit=20)
        if looks_like_image_url(str(url))
    ][:12]
    price, currency = parse_price(raw_record)
    room_type = first_nonempty(
        text_value(raw_record.get("roomType")),
        text_value(raw_record.get("listingObjType")),
        text_value(raw_record.get("propertyType")),
        text_value(first_recursive_value(raw_record, {"roomType", "propertyType", "listingObjType"})),
    )
    badges = first_nonempty(
        parse_list_text(raw_record.get("badges")),
        parse_list_text(raw_record.get("formattedBadges")),
        parse_list_text(first_recursive_value(raw_record, {"badges", "formattedBadges"})),
    )
    url = first_nonempty(
        airbnb_url(raw_record.get("url")),
        airbnb_url(raw_record.get("sharingUrl")),
        airbnb_url(raw_record.get("canonicalUrl")),
        airbnb_url(first_recursive_value(raw_record, {"url", "sharingUrl", "canonicalUrl"})),
    )
    if not url and listing_id not in (None, ""):
        url = f"https://www.airbnb.com/rooms/{listing_id}"

    return {
        "airbnb_listing_id": str(listing_id) if listing_id not in (None, "") else None,
        "name": name,
        "property_url": url,
        "address": text_value(first_recursive_value(raw_record, {"address", "locationTitle"})),
        "city": text_value(first_recursive_value(raw_record, {"city", "localizedCity"})),
        "country_code": text_value(first_recursive_value(raw_record, {"country", "countryCode"})),
        "latitude": latitude,
        "longitude": longitude,
        "display_location": text_value(first_recursive_value(raw_record, {"location", "locationTitle"})),
        "review_score": rating,
        "review_count": int(review_count) if review_count is not None else None,
        "review_score_text": text_value(first_recursive_value(raw_record, {"ratingText", "reviewsCountText"})),
        "star_rating": None,
        "description": text_value(first_recursive_value(raw_record, {"description", "summary"})),
        "description_summary": text_value(first_recursive_value(raw_record, {"subtitle", "name", "title"})),
        "photo_url": images[0] if images else None,
        "gallery_photo_urls": images,
        "property_badges": badges,
        "full_facilities": first_nonempty(
            parse_list_text(raw_record.get("highlights")),
            parse_list_text(raw_record.get("amenities")),
            parse_list_text(first_recursive_value(raw_record, {"highlights", "amenities"})),
        ),
        "accommodation_type": room_type,
        "price": price,
        "currency": currency or "USD",
        "available": True,
        "raw": raw_record,
    }


def parse_airbnb_review(raw_record: dict[str, Any]) -> dict[str, Any]:
    """Convert one raw Airbnb review into a simple intermediate record."""
    return {
        "review_id": first_nonempty(
            raw_record.get("reviewId"),
            raw_record.get("review_id"),
            raw_record.get("id"),
            first_recursive_value(raw_record, {"reviewId", "review_id"}),
        ),
        "reviewer_id": first_nonempty(
            raw_record.get("reviewerId"),
            raw_record.get("authorId"),
            first_recursive_value(raw_record, {"reviewerId", "authorId", "userId"}),
        ),
        "reviewer_name": first_nonempty(
            text_value(raw_record.get("reviewer")),
            text_value(raw_record.get("author")),
            text_value(raw_record.get("user")),
            text_value(first_recursive_value(raw_record, {"firstName", "displayName", "name"})),
        ),
        "reviewer_country": text_value(
            first_recursive_value(raw_record, {"country", "location", "hometown"})
        ),
        "review_score": first_nonempty(
            numeric_value(raw_record.get("rating")),
            numeric_value(raw_record.get("reviewRating")),
            numeric_value(first_recursive_value(raw_record, {"rating", "reviewRating"})),
        ),
        "review_title": first_nonempty(
            text_value(raw_record.get("title")),
            text_value(raw_record.get("heading")),
        ),
        "positive_text": None,
        "negative_text": None,
        "review_text": first_nonempty(
            text_value(raw_record.get("comments")),
            text_value(raw_record.get("comment")),
            text_value(raw_record.get("text")),
            text_value(raw_record.get("localizedReview")),
            text_value(first_recursive_value(raw_record, {"comments", "comment", "text", "localizedReview"})),
        ),
        "review_date": first_nonempty(
            text_value(raw_record.get("createdAt")),
            text_value(raw_record.get("created_at")),
            text_value(raw_record.get("date")),
            text_value(first_recursive_value(raw_record, {"createdAt", "created_at", "date"})),
        ),
        "stayed_date": first_nonempty(
            text_value(raw_record.get("localizedDate")),
            text_value(raw_record.get("stayDate")),
            text_value(raw_record.get("tripDate")),
            text_value(first_recursive_value(raw_record, {"localizedDate", "stayDate", "tripDate"})),
        ),
        "room_name": None,
        "language": text_value(
            first_recursive_value(raw_record, {"language", "languageCode", "locale"})
        ),
        "response_id": first_nonempty(
            first_recursive_value(raw_record, {"responseId", "hostResponseId"}),
            None,
        ),
        "response_text": first_nonempty(
            text_value(first_recursive_value(raw_record, {"hostResponse", "response"})),
            None,
        ),
        "response_date": text_value(
            first_recursive_value(raw_record, {"responseDate", "hostResponseDate"})
        ),
        "responder_name": text_value(
            first_recursive_value(raw_record, {"hostName", "responderName"})
        ),
        "responder_role": "host" if first_recursive_value(raw_record, {"hostResponse", "response"}) else None,
    }
