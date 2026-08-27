"""Prepare deterministic embedding chunks from approved normalized JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from ai.contracts import AIAttraction, KnowledgeRecord
from ai.retrieval_pipeline import build_attraction_chunk, build_knowledge_chunk


def prepare_corpus(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Validate approved records and return stable embedding-ready chunks."""

    allowed_keys = {"attractions", "knowledge"}
    unknown = set(payload) - allowed_keys
    if unknown:
        raise ValueError(f"Unsupported corpus sections: {', '.join(sorted(unknown))}.")
    attractions = payload.get("attractions", [])
    knowledge = payload.get("knowledge", [])
    if not isinstance(attractions, list) or not isinstance(knowledge, list):
        raise ValueError("Corpus sections must be JSON lists.")

    chunks = [
        build_attraction_chunk(AIAttraction.model_validate(record))
        for record in attractions
    ]
    chunks.extend(
        build_knowledge_chunk(KnowledgeRecord.model_validate(record))
        for record in knowledge
    )
    identifiers = [chunk.id for chunk in chunks]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Corpus record IDs must be unique across all sections.")
    return [chunk.model_dump(mode="json") for chunk in chunks]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the JAHAZI embedding-ready JSONL corpus."
    )
    parser.add_argument("input", type=Path, help="Approved normalized JSON input")
    parser.add_argument("output", type=Path, help="Destination JSONL file")
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Corpus input must be a JSON object.")
    chunks = prepare_corpus(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for chunk in chunks:
            output.write(json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"Prepared {len(chunks)} embedding-ready records at {args.output}.")


if __name__ == "__main__":
    main()
