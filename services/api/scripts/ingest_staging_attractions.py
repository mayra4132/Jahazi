"""Index active staging attractions for the Phase 1 retrieval smoke test."""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.retrieval import index_attractions, search_places
from app.ai.staging import fetch_staging_attractions


def main() -> None:
    sample_size = int(os.getenv("AI_STAGING_SAMPLE_SIZE", "25"))
    if sample_size < 20:
        raise ValueError("Phase 1 requires AI_STAGING_SAMPLE_SIZE >= 20.")

    persist_directory = BACKEND_DIR / "chroma_db"
    attractions = fetch_staging_attractions(limit=sample_size)
    if len(attractions) < 20:
        raise RuntimeError(
            f"Phase 1 requires at least 20 active records; received {len(attractions)}."
        )

    count = index_attractions(attractions, persist_directory)
    results = search_places(
        "Zanzibar history culture architecture",
        persist_directory,
        limit=3,
    )
    print(f"Upserted {count} staging attractions (reruns do not duplicate IDs).")
    print("Smoke query results:")
    for result in results:
        print(f"- {result.id}: {result.name} ({result.location})")


if __name__ == "__main__":
    main()
