from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb

from ai.embeddings import (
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
    source_identifier: str | None = None
    source_url: str | None = None


def load_places(
    data_file: Path,
) -> list[dict[str, Any]]:
    """
    Load and validate tourism places from a JSON file.
    """

    with data_file.open(
        "r",
        encoding="utf-8",
    ) as file:
        places = json.load(file)

    if not isinstance(places, list):
        raise ValueError(
            "The places file must contain a JSON list."
        )

    for index, place in enumerate(places, start=1):
        result = validate_place_record(place)

        if not result.is_valid:
            raise ValueError(
                f"Invalid place record at position {index}: "
                + "; ".join(result.errors)
            )

    return places


def get_chroma_client(
    persist_directory: Path,
) -> chromadb.PersistentClient:
    """
    Create a persistent ChromaDB client.
    """

    persist_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    return chromadb.PersistentClient(
        path=str(persist_directory)
    )


def index_places(
    places: list[dict[str, Any]],
    persist_directory: Path,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> int:
    """
    Idempotently insert or update the supplied place records.
    """

    client = get_chroma_client(persist_directory)

    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={
            "description": "JAHAZI Zanzibar tourism places"
        },
    )

    documents = [
        build_embedding_text(place)
        for place in places
    ]

    embeddings = embed_texts(documents)

    ids = [
        str(place["id"])
        for place in places
    ]

    metadatas = [
        {
            "id": place["id"],
            "name": place["name"],
            "category": place["category"],
            "location": place["location"],
            "estimated_cost_tzs": (
                place["estimated_cost_tzs"]
                if place["estimated_cost_tzs"] is not None
                else -1
            ),
            "budget_level": place["budget_level"],
            "interests": ",".join(place["interests"]),
            "website": place["website"] or "",
            "source": place["source"],
        }
        for place in places
    ]

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return len(ids)


def index_attractions(
    attractions: list[dict[str, Any]],
    persist_directory: Path,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> int:
    """Idempotently index official staging records by attraction ID."""
    if not attractions:
        return 0
    client = get_chroma_client(persist_directory)
    collection = client.get_or_create_collection(name=collection_name)
    documents = [build_attraction_embedding_text(item) for item in attractions]
    embeddings = embed_texts(documents)
    ids = [str(item["id"]) for item in attractions]
    metadatas = [
        {
            "id": str(item["id"]),
            "name": str(item["name"]),
            "category": str(item["category"]),
            "location": str(item["area"]),
            "estimated_cost_tzs": -1,
            "budget_level": str(item.get("price_band") or "unknown"),
            "interests": "",
            "website": str(item.get("source_url") or ""),
            "source": str(item.get("source_name") or "staging database"),
            "source_identifier": str(item.get("source_identifier") or ""),
            "source_url": str(item.get("source_url") or ""),
        }
        for item in attractions
    ]
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(ids)


def search_places(
    query: str,
    persist_directory: Path,
    limit: int = 5,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    where: dict[str, Any] | None = None,
) -> list[RetrievalResult]:
    """
    Retrieve the most semantically relevant place records.
    """

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError(
            "Search query must not be empty."
        )

    if limit < 1:
        raise ValueError(
            "Search limit must be at least 1."
        )

    client = get_chroma_client(persist_directory)

    collection = client.get_collection(
        name=collection_name
    )

    query_embedding = embed_texts(
        [cleaned_query]
    )[0]

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=limit,
        where=where,
        include=[
            "metadatas",
            "documents",
            "distances",
        ],
    )

    metadatas = result["metadatas"][0]
    documents = result["documents"][0]
    distances = result["distances"][0]

    retrieved: list[RetrievalResult] = []

    for metadata, document, distance in zip(
        metadatas,
        documents,
        distances,
        strict=True,
    ):
        description = _extract_description(document)

        estimated_cost = metadata.get(
            "estimated_cost_tzs"
        )

        if estimated_cost == -1:
            estimated_cost = None

        retrieved.append(
            RetrievalResult(
                id=str(metadata["id"]),
                name=str(metadata["name"]),
                category=str(metadata["category"]),
                location=str(metadata["location"]),
                description=description,
                estimated_cost_tzs=estimated_cost,
                budget_level=str(
                    metadata["budget_level"]
                ),
                interests=[
                    value.strip()
                    for value in str(
                        metadata["interests"]
                    ).split(",")
                    if value.strip()
                ],
                website=(
                    str(metadata["website"])
                    if metadata.get("website")
                    else None
                ),
                source=str(metadata["source"]),
                distance=float(distance),
                source_identifier=(
                    str(metadata["source_identifier"])
                    if metadata.get("source_identifier")
                    else None
                ),
                source_url=(
                    str(metadata["source_url"])
                    if metadata.get("source_url")
                    else None
                ),
            )
        )

    return retrieved


def _extract_description(
    embedding_document: str,
) -> str:
    """
    Recover the description from the generated embedding text.
    """

    for line in embedding_document.splitlines():
        if line.startswith("Description: "):
            return line.removeprefix(
                "Description: "
            )

    return ""
