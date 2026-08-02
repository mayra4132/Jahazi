from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from functools import lru_cache
from typing import Sequence

from sentence_transformers import SentenceTransformer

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


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    errors: list[str]


def validate_place_record(place: dict[str, Any]) -> ValidationResult:
    """
    Validate whether a tourism place record is suitable for indexing.

    A record may have null values for:
    - estimated_cost_tzs
    - website
    """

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
            errors.append(
                f"Field '{field_name}' must be a non-empty string."
            )

    interests = place.get("interests")

    if not isinstance(interests, list) or not interests:
        errors.append(
            "Field 'interests' must be a non-empty list."
        )
    elif not all(
        isinstance(interest, str) and interest.strip()
        for interest in interests
    ):
        errors.append(
            "Every item in 'interests' must be a non-empty string."
        )

    estimated_cost = place.get("estimated_cost_tzs")

    if estimated_cost is not None:
        if not isinstance(estimated_cost, int):
            errors.append(
                "Field 'estimated_cost_tzs' must be an integer or null."
            )
        elif estimated_cost < 0:
            errors.append(
                "Field 'estimated_cost_tzs' cannot be negative."
            )

    website = place.get("website")

    if website is not None and not isinstance(website, str):
        errors.append(
            "Field 'website' must be a string or null."
        )

    return ValidationResult(
        is_valid=not errors,
        errors=errors,
    )


def build_embedding_text(place: dict[str, Any]) -> str:
    """
    Convert one validated tourism record into readable text for embedding.
    """

    validation = validate_place_record(place)

    if not validation.is_valid:
        raise ValueError(
            "Invalid place record: "
            + "; ".join(validation.errors)
        )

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

DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embedding_model(
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> SentenceTransformer:
    """
    Load and cache the embedding model.

    The model is loaded once and reused for future requests.
    """
    return SentenceTransformer(model_name)


def embed_texts(
    texts: Sequence[str],
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> list[list[float]]:
    """
    Convert multiple text strings into embedding vectors.
    """

    if not texts:
        return []

    cleaned_texts = [
        text.strip()
        for text in texts
    ]

    if any(not text for text in cleaned_texts):
        raise ValueError(
            "All texts supplied for embedding must be non-empty."
        )

    model = get_embedding_model(model_name)

    embeddings = model.encode(
        cleaned_texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return embeddings.tolist()


def embed_place_records(
    places: Sequence[dict[str, Any]],
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> list[list[float]]:
    """
    Validate tourism records and convert them into embedding vectors.
    """

    embedding_texts = [
        build_embedding_text(place)
        for place in places
    ]

    return embed_texts(
        embedding_texts,
        model_name=model_name,
    )


def build_attraction_embedding_text(attraction: dict[str, Any]) -> str:
    """Build embedding text from the official staging attraction schema."""
    from ai.staging import format_attraction_context

    return format_attraction_context(attraction)
