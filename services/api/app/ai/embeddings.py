from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from typing import Any, Sequence


REQUIRED_FIELDS = {
    "id",
    "name",
    "category",
    "location",
    "description",
    "budget_level",
    "interests",
    "source",
}

DEFAULT_EMBEDDING_MODEL = "jahazi-local-hash-v1"
DEFAULT_VECTOR_SIZE = 256
_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    errors: list[str]


def validate_place_record(place: dict[str, Any]) -> ValidationResult:
    errors: list[str] = []
    missing_fields = REQUIRED_FIELDS - place.keys()

    if missing_fields:
        errors.append(
            f"Missing required fields: {', '.join(sorted(missing_fields))}"
        )

    if "id" in place and not isinstance(place["id"], int):
        errors.append("Field 'id' must be an integer.")

    for field_name in (
        "name",
        "category",
        "location",
        "description",
        "budget_level",
        "source",
    ):
        value = place.get(field_name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"Field '{field_name}' must be a non-empty string.")

    interests = place.get("interests")
    if not isinstance(interests, list) or not interests:
        errors.append("Field 'interests' must be a non-empty list.")
    elif not all(
        isinstance(interest, str) and interest.strip()
        for interest in interests
    ):
        errors.append("Every item in 'interests' must be a non-empty string.")

    estimated_cost = place.get("estimated_cost_tzs")
    if estimated_cost is not None:
        if not isinstance(estimated_cost, int):
            errors.append("Field 'estimated_cost_tzs' must be an integer or null.")
        elif estimated_cost < 0:
            errors.append("Field 'estimated_cost_tzs' cannot be negative.")

    website = place.get("website")
    if website is not None and not isinstance(website, str):
        errors.append("Field 'website' must be a string or null.")

    return ValidationResult(is_valid=not errors, errors=errors)


def build_embedding_text(place: dict[str, Any]) -> str:
    validation = validate_place_record(place)
    if not validation.is_valid:
        raise ValueError("Invalid place record: " + "; ".join(validation.errors))

    interests = ", ".join(place["interests"])
    return "\n".join(
        [
            f"Name: {place['name']}",
            f"Category: {place['category']}",
            f"Location: {place['location']}",
            f"Description: {place['description']}",
            f"Budget level: {place['budget_level']}",
            f"Interests: {interests}",
        ]
    )


def _local_hash_embedding(text: str, vector_size: int = DEFAULT_VECTOR_SIZE) -> list[float]:
    vector = [0.0] * vector_size
    tokens = _TOKEN_RE.findall(text.lower())

    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest, "big") % vector_size
        vector[bucket] += 1.0

    norm = math.sqrt(sum(value * value for value in vector))
    if norm:
        vector = [value / norm for value in vector]
    return vector


def embed_texts(
    texts: Sequence[str],
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> list[list[float]]:
    del model_name  # Kept for API compatibility.
    if not texts:
        return []

    cleaned_texts = [text.strip() for text in texts]
    if any(not text for text in cleaned_texts):
        raise ValueError("All texts supplied for embedding must be non-empty.")

    return [_local_hash_embedding(text) for text in cleaned_texts]


def embed_place_records(
    places: Sequence[dict[str, Any]],
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> list[list[float]]:
    return embed_texts(
        [build_embedding_text(place) for place in places],
        model_name=model_name,
    )


def build_attraction_embedding_text(attraction: dict[str, Any]) -> str:
    from app.ai.staging import format_attraction_context
    return format_attraction_context(attraction)
