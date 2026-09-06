"""Tripadvisor parser helpers."""

from typing import Any

from utils.helpers import first_nonempty, join_values, nested_get, normalize_booking_url


def first_recursive_value(data: Any, names: set[str]) -> Any:
    if isinstance(data, dict):
        for key, value in data.items():
            if key in names and value not in (None, "", [], {}):
                return value
        for value in data.values():
            found = first_recursive_value(value, names)
            if found not in (None, "", [], {}):
                return found
    elif isinstance(data, list):
        for value in data:
            found = first_recursive_value(value, names)
            if found not in (None, "", [], {}):
                return found
    return None


def text_value(value: Any) -> str | None:
    if value in (None, "", [], {}):
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        return first_nonempty(
            value.get("text"),
            value.get("string"),
            value.get("localizedString"),
            value.get("displayName"),
            value.get("name"),
            value.get("title"),
            value.get("value"),
        )
    return None


def numeric_value(value: Any) -> Any:
    if value in (None, "", [], {}):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, dict):
        value = first_nonempty(
            value.get("value"),
            value.get("amount"),
            value.get("rating"),
            value.get("count"),
            value.get("number"),
        )
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


_TRIPADVISOR_NON_LISTING_PATH_MARKERS = (
    "/profile/",
    "/memberoverlay",
    "/members/",
    "/help/",
    "/forum",
)


def tripadvisor_url(value: Any) -> str | None:
    text = text_value(value)
    if not text:
        return None
    if text.startswith("http"):
        url = text
    elif text.startswith("/"):
        url = "https://www.tripadvisor.com" + text
    else:
        return None

    lowered = url.lower()
    if any(marker in lowered for marker in _TRIPADVISOR_NON_LISTING_PATH_MARKERS):
        return None
    return url


def first_recursive_valid_url(data: Any, names: set[str]) -> str | None:
    """Like first_recursive_value, but keeps searching nested structures
    until it finds a URL that survives tripadvisor_url's validity check,
    instead of stopping at the first match (which may be a reviewer
    profile link or other non-listing URL) and giving up."""

    def walk(value: Any) -> str | None:
        if isinstance(value, dict):
            for key, sub_value in value.items():
                if key in names:
                    candidate = tripadvisor_url(sub_value)
                    if candidate:
                        return candidate
            for sub_value in value.values():
                found = walk(sub_value)
                if found:
                    return found
        elif isinstance(value, list):
            for item in value:
                found = walk(item)
                if found:
                    return found
        return None

    return walk(data)


def image_url(value: Any) -> str | None:
    if isinstance(value, str) and value.startswith("http"):
        return value
    if not isinstance(value, dict):
        return None
    return first_nonempty(
        value.get("url"),
        value.get("uri"),
        value.get("imageUrl"),
        value.get("thumbnailUrl"),
        nested_get(value, "photo", "url"),
        nested_get(value, "photo", "photoSizes", 0, "url"),
    )


def collect_image_urls(data: Any, limit: int = 10) -> list[str]:
    urls: list[str] = []

    def walk(value: Any) -> None:
        if len(urls) >= limit:
            return
        url = image_url(value)
        if url and url not in urls:
            urls.append(url)
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return urls


def hotel_candidate_score(item: dict[str, Any]) -> int:
    keys = set(item)
    key_text = " ".join(keys).lower()
    score = 0
    if keys & {"locationId", "location_id", "id", "location_id"}:
        score += 1
    if keys & {"name", "title", "localizedName", "displayName"}:
        score += 2
    if "hotel" in key_text or "accommodation" in key_text:
        score += 2
    if "review" in key_text or "rating" in key_text or "bubble" in key_text:
        score += 1
    if "price" in key_text or "commerce" in key_text or "offer" in key_text:
        score += 1
    return score


def restaurant_candidate_score(item: dict[str, Any]) -> int:
    keys = set(item)
    key_text = " ".join(keys).lower()
    score = 0
    if keys & {"locationId", "location_id", "id", "location_id"}:
        score += 1
    if keys & {"name", "title", "localizedName", "displayName"}:
        score += 2
    if any(word in key_text for word in ["restaurant", "cuisine", "meal", "establishment"]):
        score += 2
    if "review" in key_text or "rating" in key_text or "bubble" in key_text:
        score += 1
    if "price" in key_text or "ranking" in key_text:
        score += 1
    return score


def attraction_candidate_score(item: dict[str, Any]) -> int:
    keys = set(item)
    key_text = " ".join(keys).lower()
    score = 0
    if keys & {"locationId", "location_id", "productId", "id", "cardLink"}:
        score += 1
    if keys & {"name", "title", "localizedName", "displayName"}:
        score += 2
    if any(
        word in key_text
        for word in ["attraction", "activity", "product", "duration", "itinerary", "operator"]
    ):
        score += 2
    if "review" in key_text or "rating" in key_text or "bubble" in key_text:
        score += 1
    if "price" in key_text or "commerce" in key_text or "offer" in key_text:
        score += 1
    return score


def find_hotel_candidates(data: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if hotel_candidate_score(value) >= 4:
                candidates.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return candidates


def find_restaurant_candidates(data: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if restaurant_candidate_score(value) >= 4:
                candidates.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return candidates


def find_attraction_candidates(data: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if attraction_candidate_score(value) >= 4:
                candidates.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return candidates


def parse_list_text(value: Any) -> str | None:
    if isinstance(value, list):
        return join_values([text_value(item) for item in value])
    return text_value(value)


def parse_tripadvisor_hotel(raw_record: dict[str, Any]) -> dict[str, Any]:
    location_id = first_nonempty(
        raw_record.get("locationId"),
        raw_record.get("location_id"),
        raw_record.get("locationID"),
        raw_record.get("id"),
        first_recursive_value(raw_record, {"locationId", "location_id"}),
    )
    name = first_nonempty(
        text_value(raw_record.get("name")),
        text_value(raw_record.get("title")),
        text_value(raw_record.get("localizedName")),
        text_value(raw_record.get("displayName")),
        text_value(first_recursive_value(raw_record, {"name", "title"})),
    )
    rating = first_nonempty(
        numeric_value(raw_record.get("bubbleRating")),
        numeric_value(raw_record.get("rating")),
        numeric_value(raw_record.get("reviewRating")),
        numeric_value(first_recursive_value(raw_record, {"bubbleRating", "rating"})),
    )
    review_count = first_nonempty(
        numeric_value(raw_record.get("reviewCount")),
        numeric_value(raw_record.get("numReviews")),
        numeric_value(raw_record.get("reviewsCount")),
        numeric_value(first_recursive_value(raw_record, {"reviewCount", "numReviews"})),
    )
    latitude = first_nonempty(
        numeric_value(raw_record.get("latitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "latitude")),
        numeric_value(nested_get(raw_record, "coordinates", "latitude")),
        numeric_value(first_recursive_value(raw_record, {"latitude"})),
    )
    longitude = first_nonempty(
        numeric_value(raw_record.get("longitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "longitude")),
        numeric_value(nested_get(raw_record, "coordinates", "longitude")),
        numeric_value(first_recursive_value(raw_record, {"longitude"})),
    )
    images = collect_image_urls(raw_record)

    amenities = first_nonempty(
        raw_record.get("amenities"),
        raw_record.get("hotelAmenities"),
        raw_record.get("popularAmenities"),
        [],
    )
    if isinstance(amenities, list):
        amenity_text = join_values([text_value(item) for item in amenities])
    else:
        amenity_text = text_value(amenities)

    price = first_nonempty(
        numeric_value(raw_record.get("price")),
        numeric_value(raw_record.get("priceForDisplay")),
        numeric_value(first_recursive_value(raw_record, {"price", "amount"})),
    )

    url = first_nonempty(
        tripadvisor_url(raw_record.get("detailPageUrl")),
        tripadvisor_url(raw_record.get("url")),
        tripadvisor_url(raw_record.get("commerceUrl")),
        first_recursive_valid_url(raw_record, {"url", "detailPageUrl", "webLinkUrl"}),
    )

    return {
        "tripadvisor_hotel_id": str(location_id) if location_id not in (None, "") else None,
        "name": name,
        "property_url": normalize_booking_url(url),
        "address": text_value(first_recursive_value(raw_record, {"address", "streetAddress"})),
        "city": text_value(first_recursive_value(raw_record, {"city", "cityName"})),
        "country_code": text_value(first_recursive_value(raw_record, {"country", "countryCode"})),
        "latitude": latitude,
        "longitude": longitude,
        "display_location": text_value(first_recursive_value(raw_record, {"secondaryInfo", "locationString"})),
        "review_score": rating,
        "review_count": int(review_count) if review_count is not None else None,
        "review_score_text": text_value(first_recursive_value(raw_record, {"bubbleRatingText", "ratingText"})),
        "star_rating": numeric_value(first_recursive_value(raw_record, {"hotelClass", "starRating"})),
        "description": text_value(first_recursive_value(raw_record, {"description", "overview"})),
        "description_summary": text_value(first_recursive_value(raw_record, {"snippet", "summary"})),
        "photo_url": images[0] if images else None,
        "gallery_photo_urls": images,
        "property_badges": text_value(first_recursive_value(raw_record, {"awardInfo", "badgeText"})),
        "full_facilities": amenity_text,
        "price": price,
        "currency": text_value(first_recursive_value(raw_record, {"currency", "currencyCode"})),
        "raw": raw_record,
    }


def parse_tripadvisor_restaurant(raw_record: dict[str, Any]) -> dict[str, Any]:
    location_id = first_nonempty(
        raw_record.get("locationId"),
        raw_record.get("location_id"),
        raw_record.get("locationID"),
        raw_record.get("id"),
        first_recursive_value(raw_record, {"locationId", "location_id"}),
    )
    name = first_nonempty(
        text_value(raw_record.get("name")),
        text_value(raw_record.get("title")),
        text_value(raw_record.get("localizedName")),
        text_value(raw_record.get("displayName")),
        text_value(first_recursive_value(raw_record, {"name", "title"})),
    )
    rating = first_nonempty(
        numeric_value(raw_record.get("bubbleRating")),
        numeric_value(raw_record.get("rating")),
        numeric_value(raw_record.get("reviewRating")),
        numeric_value(first_recursive_value(raw_record, {"bubbleRating", "rating"})),
    )
    review_count = first_nonempty(
        numeric_value(raw_record.get("reviewCount")),
        numeric_value(raw_record.get("numReviews")),
        numeric_value(raw_record.get("reviewsCount")),
        numeric_value(first_recursive_value(raw_record, {"reviewCount", "numReviews"})),
    )
    latitude = first_nonempty(
        numeric_value(raw_record.get("latitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "latitude")),
        numeric_value(nested_get(raw_record, "coordinates", "latitude")),
        numeric_value(first_recursive_value(raw_record, {"latitude"})),
    )
    longitude = first_nonempty(
        numeric_value(raw_record.get("longitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "longitude")),
        numeric_value(nested_get(raw_record, "coordinates", "longitude")),
        numeric_value(first_recursive_value(raw_record, {"longitude"})),
    )
    images = collect_image_urls(raw_record)
    url = first_nonempty(
        tripadvisor_url(raw_record.get("detailPageUrl")),
        tripadvisor_url(raw_record.get("url")),
        first_recursive_valid_url(raw_record, {"url", "detailPageUrl", "webLinkUrl"}),
    )
    cuisine = first_nonempty(
        parse_list_text(raw_record.get("cuisines")),
        parse_list_text(raw_record.get("cuisine")),
        parse_list_text(first_recursive_value(raw_record, {"cuisines", "cuisine"})),
    )
    meals = first_nonempty(
        parse_list_text(raw_record.get("meals")),
        parse_list_text(first_recursive_value(raw_record, {"meals", "mealTypes"})),
    )
    features = first_nonempty(
        parse_list_text(raw_record.get("features")),
        parse_list_text(raw_record.get("dietaryRestrictions")),
        parse_list_text(first_recursive_value(raw_record, {"features", "dietaryRestrictions"})),
    )

    return {
        "tripadvisor_restaurant_id": str(location_id) if location_id not in (None, "") else None,
        "name": name,
        "property_url": normalize_booking_url(url),
        "address": text_value(first_recursive_value(raw_record, {"address", "streetAddress"})),
        "city": text_value(first_recursive_value(raw_record, {"city", "cityName"})),
        "country_code": text_value(first_recursive_value(raw_record, {"country", "countryCode"})),
        "latitude": latitude,
        "longitude": longitude,
        "display_location": text_value(first_recursive_value(raw_record, {"secondaryInfo", "locationString"})),
        "review_score": rating,
        "review_count": int(review_count) if review_count is not None else None,
        "review_score_text": text_value(first_recursive_value(raw_record, {"bubbleRatingText", "ratingText"})),
        "description": text_value(first_recursive_value(raw_record, {"description", "overview"})),
        "description_summary": text_value(first_recursive_value(raw_record, {"snippet", "summary"})),
        "photo_url": images[0] if images else None,
        "gallery_photo_urls": images,
        "restaurant_type": first_nonempty(cuisine, meals),
        "price_level": text_value(first_recursive_value(raw_record, {"priceTag", "priceLevel", "priceRange"})),
        "property_badges": text_value(first_recursive_value(raw_record, {"awardInfo", "badgeText"})),
        "full_facilities": features,
        "raw": raw_record,
    }


def parse_tripadvisor_attraction(raw_record: dict[str, Any]) -> dict[str, Any]:
    product_id = first_nonempty(
        raw_record.get("productId"),
        raw_record.get("locationId"),
        raw_record.get("location_id"),
        raw_record.get("locationID"),
        raw_record.get("id"),
        first_recursive_value(raw_record, {"productId", "locationId", "location_id"}),
    )
    name = first_nonempty(
        text_value(raw_record.get("name")),
        text_value(raw_record.get("title")),
        text_value(raw_record.get("localizedName")),
        text_value(raw_record.get("displayName")),
        text_value(first_recursive_value(raw_record, {"name", "title"})),
    )
    rating = first_nonempty(
        numeric_value(raw_record.get("bubbleRating")),
        numeric_value(raw_record.get("rating")),
        numeric_value(raw_record.get("reviewRating")),
        numeric_value(first_recursive_value(raw_record, {"bubbleRating", "rating"})),
    )
    review_count = first_nonempty(
        numeric_value(raw_record.get("reviewCount")),
        numeric_value(raw_record.get("numReviews")),
        numeric_value(raw_record.get("reviewsCount")),
        numeric_value(first_recursive_value(raw_record, {"reviewCount", "numReviews"})),
    )
    latitude = first_nonempty(
        numeric_value(raw_record.get("latitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "latitude")),
        numeric_value(nested_get(raw_record, "coordinates", "latitude")),
        numeric_value(first_recursive_value(raw_record, {"latitude"})),
    )
    longitude = first_nonempty(
        numeric_value(raw_record.get("longitude")),
        numeric_value(nested_get(raw_record, "geoPoint", "longitude")),
        numeric_value(nested_get(raw_record, "coordinates", "longitude")),
        numeric_value(first_recursive_value(raw_record, {"longitude"})),
    )
    images = collect_image_urls(raw_record)
    url = first_nonempty(
        tripadvisor_url(raw_record.get("cardLink")),
        tripadvisor_url(raw_record.get("detailPageUrl")),
        tripadvisor_url(raw_record.get("url")),
        first_recursive_valid_url(raw_record, {"url", "cardLink", "detailPageUrl", "webLinkUrl"}),
    )
    categories = first_nonempty(
        parse_list_text(raw_record.get("categories")),
        parse_list_text(raw_record.get("category")),
        parse_list_text(raw_record.get("tags")),
        parse_list_text(first_recursive_value(raw_record, {"categories", "category", "tags"})),
    )
    duration = first_nonempty(
        text_value(raw_record.get("duration")),
        text_value(raw_record.get("durationLabel")),
        text_value(first_recursive_value(raw_record, {"duration", "durationLabel"})),
    )
    price = first_nonempty(
        numeric_value(raw_record.get("price")),
        numeric_value(raw_record.get("fromPrice")),
        numeric_value(raw_record.get("priceForDisplay")),
        numeric_value(first_recursive_value(raw_record, {"price", "fromPrice", "amount"})),
    )
    feature_text = first_nonempty(
        parse_list_text(raw_record.get("highlights")),
        parse_list_text(raw_record.get("features")),
        parse_list_text(raw_record.get("badges")),
        parse_list_text(first_recursive_value(raw_record, {"highlights", "features", "badges"})),
    )

    return {
        "tripadvisor_attraction_id": str(product_id) if product_id not in (None, "") else None,
        "name": name,
        "property_url": normalize_booking_url(url),
        "address": text_value(first_recursive_value(raw_record, {"address", "streetAddress"})),
        "city": text_value(first_recursive_value(raw_record, {"city", "cityName"})),
        "country_code": text_value(first_recursive_value(raw_record, {"country", "countryCode"})),
        "latitude": latitude,
        "longitude": longitude,
        "display_location": text_value(first_recursive_value(raw_record, {"secondaryInfo", "locationString"})),
        "review_score": rating,
        "review_count": int(review_count) if review_count is not None else None,
        "review_score_text": text_value(first_recursive_value(raw_record, {"bubbleRatingText", "ratingText"})),
        "description": text_value(first_recursive_value(raw_record, {"description", "overview"})),
        "description_summary": text_value(first_recursive_value(raw_record, {"snippet", "summary", "shortDescription"})),
        "photo_url": images[0] if images else None,
        "gallery_photo_urls": images,
        "activity_type": categories,
        "category_labels": categories,
        "tag_labels": parse_list_text(first_recursive_value(raw_record, {"tags"})),
        "duration_label": duration,
        "price": price,
        "currency": text_value(first_recursive_value(raw_record, {"currency", "currencyCode"})),
        "available": None,
        "free_cancellation": bool(
            "free cancellation" in str(raw_record).lower()
        ),
        "booking_required": None,
        "guided_tour": "tour" in str(categories or name or "").lower(),
        "family_friendly": "family" in str(raw_record).lower(),
        "badges": parse_list_text(first_recursive_value(raw_record, {"badges", "labels"})),
        "features": feature_text,
        "raw": raw_record,
    }


def parse_tripadvisor_place(raw_record: dict[str, Any]) -> dict[str, Any]:
    """Convert one raw Tripadvisor place into a simple intermediate record."""
    return parse_tripadvisor_hotel(raw_record)


def parse_tripadvisor_review(raw_record: dict[str, Any]) -> dict[str, Any]:
    """Convert one raw Tripadvisor review into a simple intermediate record."""
    return raw_record
