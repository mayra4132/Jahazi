from pathlib import Path
from typing import Any

import chromadb


BASE_DIR = Path(__file__).resolve().parent.parent.parent
CHROMA_DIR = BASE_DIR / "chroma_data"
COLLECTION_NAME = "zanzibar_tourism"


def get_collection():
    """
    Connect to the persistent Zanzibar tourism ChromaDB collection.
    """

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "Verified Zanzibar tourism information"
        },
    )


def search_knowledge_base(
    query: str,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """
    Search the Zanzibar tourism knowledge base semantically.
    """

    clean_query = query.strip()

    if not clean_query:
        return []

    collection = get_collection()

    document_count = collection.count()

    if document_count == 0:
        return []

    result = collection.query(
        query_texts=[clean_query],
        n_results=min(limit, document_count),
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    ids = result.get("ids", [[]])[0]
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    matches: list[dict[str, Any]] = []

    for document_id, document, metadata, distance in zip(
        ids,
        documents,
        metadatas,
        distances,
    ):
        distance_value = float(distance)

        # Smaller distance means a more relevant result.
        # Results above 0.95 are ignored for now.
        if distance_value > 0.95:
            continue

        metadata = metadata or {}

        matches.append(
            {
                "id": document_id,
                "title": metadata.get("title", document_id),
                "filename": metadata.get("filename"),
                "source": metadata.get("source"),
                "content": document,
                "distance": round(distance_value, 4),
            }
        )

    return matches
