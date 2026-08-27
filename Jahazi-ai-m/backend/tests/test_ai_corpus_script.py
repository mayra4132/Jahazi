"""Tests for the Phase 2 embedding-corpus preparation script."""

import pytest

from scripts.prepare_ai_corpus import prepare_corpus


def payload() -> dict:
    return {
        "attractions": [
            {
                "id": "attraction-001",
                "name": "Old Fort",
                "category": "history",
                "area": "Stone Town",
                "description": "An approved historic attraction.",
                "source_identifier": "source-a-001",
            }
        ],
        "knowledge": [
            {
                "id": "knowledge-001",
                "topic": "culture",
                "content": "Approved cultural guidance.",
                "source": {
                    "record_id": "knowledge-001",
                    "source_identifier": "source-k-001",
                },
            }
        ],
    }


def test_prepare_corpus_is_deterministic_and_traceable() -> None:
    first = prepare_corpus(payload())
    second = prepare_corpus(payload())

    assert first == second
    assert [record["id"] for record in first] == [
        "attraction-001",
        "knowledge-001",
    ]
    assert first[0]["metadata"]["source_identifier"] == "source-a-001"
    assert first[1]["metadata"]["record_type"] == "travel_knowledge"


def test_prepare_corpus_rejects_cross_section_duplicate_ids() -> None:
    invalid = payload()
    invalid["knowledge"][0]["id"] = "attraction-001"
    invalid["knowledge"][0]["source"]["record_id"] = "attraction-001"

    with pytest.raises(ValueError, match="unique"):
        prepare_corpus(invalid)
