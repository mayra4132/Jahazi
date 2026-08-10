from pathlib import Path

import chromadb


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCUMENTS_DIR = BASE_DIR / "backend" / "data" / "documents"
CHROMA_DIR = BASE_DIR / "chroma_data"

COLLECTION_NAME = "zanzibar_tourism"


def load_documents() -> list[dict[str, str]]:
    """
    Read all text documents from backend/data/documents.
    """

    documents = []

    for file_path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            continue

        documents.append(
            {
                "id": file_path.stem,
                "title": file_path.stem.replace("_", " ").title(),
                "content": content,
                "filename": file_path.name,
            }
        )

    return documents


def ingest_documents() -> None:
    """
    Store the tourism documents in a persistent ChromaDB collection.
    """

    documents = load_documents()

    if not documents:
        raise RuntimeError(
            f"No .txt documents were found inside {DOCUMENTS_DIR}"
        )

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "Verified Zanzibar tourism information"
        },
    )

    ids = [document["id"] for document in documents]

    texts = [document["content"] for document in documents]

    metadatas = [
        {
            "title": document["title"],
            "filename": document["filename"],
            "source": "Jahazi Zanzibar Local Tourism Knowledge Base",
        }
        for document in documents
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas,
    )

    print("ChromaDB ingestion completed successfully.")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Documents stored: {collection.count()}")
    print(f"Storage location: {CHROMA_DIR}")


if __name__ == "__main__":
    ingest_documents()
