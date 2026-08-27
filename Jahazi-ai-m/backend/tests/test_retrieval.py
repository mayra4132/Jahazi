from pathlib import Path

import pytest

from ai.retrieval import (
    index_attractions,
    index_places,
    load_places,
    search_places,
)


def test_staging_index_retains_source_traceability(
    monkeypatch,
    tmp_path: Path,
) -> None:
    captured: dict = {}

    class FakeCollection:
        def upsert(self, **kwargs) -> None:
            captured.update(kwargs)

    class FakeClient:
        def get_or_create_collection(self, **_kwargs):
            return FakeCollection()

    monkeypatch.setattr(
        "ai.retrieval.get_chroma_client", lambda _path: FakeClient()
    )
    monkeypatch.setattr(
        "ai.retrieval.embed_texts", lambda texts: [[0.0] for _ in texts]
    )

    attraction = {
        "id": "official-id-20",
        "name": "Old Fort",
        "category": "Historical site",
        "area": "Stone Town",
        "description": "A historic fort used for cultural events.",
        "source_name": "approved staging import",
        "source_identifier": "source-20",
        "source_url": "https://example.test/old-fort",
        "is_active": True,
    }

    assert index_attractions([attraction], tmp_path) == 1
    assert captured["ids"] == ["official-id-20"]
    assert captured["metadatas"][0]["source_identifier"] == "source-20"
    assert (
        captured["metadatas"][0]["source_url"]
        == "https://example.test/old-fort"
    )


@pytest.fixture
def places_file() -> Path:
    return (
        Path(__file__).resolve().parents[1]
        / "data"
        / "places.json"
    )


def test_load_places_returns_ten_records(
    places_file: Path,
) -> None:
    places = load_places(places_file)

    assert len(places) == 10
    assert places[0]["name"] == "Stone Town"


def test_index_places_indexes_all_records(
    places_file: Path,
    tmp_path: Path,
) -> None:
    places = load_places(places_file)

    indexed_count = index_places(
        places=places,
        persist_directory=tmp_path,
        collection_name="test_places_indexing",
    )

    assert indexed_count == 10


def test_index_places_rerun_is_idempotent(
    places_file: Path,
    tmp_path: Path,
) -> None:
    places = load_places(places_file)
    collection_name = "test_places_idempotency"

    first_count = index_places(places, tmp_path, collection_name)
    second_count = index_places(places, tmp_path, collection_name)

    assert first_count == second_count == 10

    import chromadb

    collection = chromadb.PersistentClient(path=str(tmp_path)).get_collection(
        collection_name
    )
    assert collection.count() == 10


def test_beach_query_returns_a_beach(
    places_file: Path,
    tmp_path: Path,
) -> None:
    places = load_places(places_file)

    index_places(
        places=places,
        persist_directory=tmp_path,
        collection_name="test_places_beach",
    )

    results = search_places(
        query="beach for swimming, relaxation and sunset",
        persist_directory=tmp_path,
        limit=3,
        collection_name="test_places_beach",
    )

    returned_names = {
        result.name
        for result in results
    }

    expected_beaches = {
        "Nungwi Beach",
        "Kendwa Beach",
        "Paje Beach",
    }

    assert returned_names.intersection(expected_beaches)


def test_history_query_returns_historical_place(
    places_file: Path,
    tmp_path: Path,
) -> None:
    places = load_places(places_file)

    index_places(
        places=places,
        persist_directory=tmp_path,
        collection_name="test_places_history",
    )

    results = search_places(
        query="history, culture and architecture in Stone Town",
        persist_directory=tmp_path,
        limit=3,
        collection_name="test_places_history",
    )

    returned_names = {
        result.name
        for result in results
    }

    expected_places = {
        "Stone Town",
        "Old Fort",
        "Prison Island",
        "Darajani Market",
    }

    assert returned_names.intersection(expected_places)


def test_empty_search_query_is_rejected(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        ValueError,
        match="must not be empty",
    ):
        search_places(
            query="   ",
            persist_directory=tmp_path,
        )


def test_invalid_limit_is_rejected(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        ValueError,
        match="at least 1",
    ):
        search_places(
            query="beach",
            persist_directory=tmp_path,
            limit=0,
        )
