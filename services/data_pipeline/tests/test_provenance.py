from datetime import UTC, datetime

from jahazi_data.provenance import create_run_id


def test_create_run_id_contains_utc_timestamp() -> None:
    run_id = create_run_id(datetime(2026, 7, 29, 8, 30, tzinfo=UTC))

    assert run_id.startswith("20260729T083000Z-")
    assert len(run_id) == 25

