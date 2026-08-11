from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.ai.embeddings import (
    build_attraction_embedding_text,
    build_embedding_text,
    embed_texts,
    validate_place_record,
)


DEFAULT_COLLECTION_NAME = "jahazi_places"


@dataclass(frozen=True)
class RetrievalResult:
    id: str
    name: str
    category: str
    location: str
    description: str
    estimated_cost_tzs: int | None
    budget_level: str
    interests: list[str]
    website: str | None
    source: str
    distance: float | None


def load_places(data_file: Path) -> list[dict[str, Any]]:
    with data_file.open("r", encoding="utf-8") as file:
        places = json.load(file)
    if not isinstance(places, list):
        raise ValueError("The places file must contain a JSON list.")
    for index, place in enumerate(places, start=1):
        result = validate_place_record(place)
        if not result.is_valid:
            raise ValueError(
                f"Invalid place record at position {index}: "
                + "; ".join(result.errors)
            )
    return places


def _collection_path(persist_directory: Path, collection_name: str) -> Path:
    persist_directory.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in collection_name
    )
    return persist_directory / f"{safe_name}.json"


def _write_index(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_index(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise ValueError(f"Collection has not been indexed yet: {path.stem}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Stored retrieval index is invalid.")
    return data


def index_places(
    places: list[dict[str, Any]],
    persist_directory: Path,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> int:
    documents = [build_embedding_text(place) for place in places]
    embeddings = embed_texts(documents)

    records: list[dict[str, Any]] = []
    for place, document, embedding in zip(places, documents, embeddings, strict=True):
        records.append(
            {
                "id": str(place["id"]),
                "name": place["name"],
                "category": place["category"],
                "location": place["location"],
                "description": place["description"],
                "estimated_cost_tzs": place.get("estimated_cost_tzs"),
                "budget_level": place["budget_level"],
                "interests": place["interests"],
                "website": place.get("website"),
                "source": place["source"],
                "document": document,
                "embedding": embedding,
            }
        )

    _write_index(_collection_path(persist_directory, collection_name), records)
    return len(records)


def index_attractions(
    attractions: list[dict[str, Any]],
    persist_directory: Path,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> int:
    if not attractions:
        return 0

    documents = [build_attraction_embedding_text(item) for item in attractions]
    embeddings = embed_texts(documents)
    records: list[dict[str, Any]] = []

    for item, document, embedding in zip(attractions, documents, embeddings, strict=True):
        records.append(
            {
                "id": str(item["id"]),
                "name": str(item["name"]),
                "category": str(item["category"]),
                "location": str(item["area"]),
                "description": str(item.get("description") or item.get("short_description") or ""),
                "estimated_cost_tzs": None,
                "budget_level": str(item.get("price_band") or "unknown"),
                "interests": [],
                "website": item.get("source_url"),
                "source": str(item.get("source_name") or "staging database"),
                "document": document,
                "embedding": embedding,
            }
        )

    _write_index(_collection_path(persist_directory, collection_name), records)
    return len(records)


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True))


def search_places(
    query: str,
    persist_directory: Path,
    limit: int = 5,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    where: dict[str, Any] | None = None,
) -> list[RetrievalResult]:
    cleaned_query = query.strip()
    if not cleaned_query:
        raise ValueError("Search query must not be empty.")
    if limit < 1:
        raise ValueError("Search limit must be at least 1.")

    query_embedding = embed_texts([cleaned_query])[0]
    records = _read_index(_collection_path(persist_directory, collection_name))

    if where:
        records = [
            record
            for record in records
            if all(record.get(key) == value for key, value in where.items())
        ]

    scored = [
        (_cosine_similarity(query_embedding, record["embedding"]), record)
        for record in records
    ]
    scored.sort(key=lambda item: item[0], reverse=True)

    results: list[RetrievalResult] = []
    for similarity, record in scored[:limit]:
        results.append(
            RetrievalResult(
                id=str(record["id"]),
                name=str(record["name"]),
                category=str(record["category"]),
                location=str(record["location"]),
                description=str(record["description"]),
                estimated_cost_tzs=record.get("estimated_cost_tzs"),
                budget_level=str(record["budget_level"]),
                interests=[str(value) for value in record.get("interests", [])],
                website=(str(record["website"]) if record.get("website") else None),
                source=str(record["source"]),
                distance=1.0 - similarity,
            )
        )
    return results
