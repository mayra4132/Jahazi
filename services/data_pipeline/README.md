# JAHAZI Data Pipeline

The pipeline preserves source snapshots, converts extracted records into the JAHAZI schema, removes duplicates, validates required fields, tracks provenance, and upserts clean records into PostgreSQL.

Planned source adapters remain separate:

- Booking.com
- Tripadvisor
- Airbnb

Pipeline stages run in this order:

`scrapers` -> `parse` -> `normalize` -> `deduplicate` -> `validate` -> `load`

Bulk raw, interim, and processed data are never committed. Only reviewed seed records and small test fixtures enter Git.

## Foundation Commands

After installing Python 3.12:

```text
python -m pip install -e ".[dev]"
jahazi-data check-workspace
jahazi-data new-run-id
pytest
```

Source URLs remain disabled and empty until the DATA role approves and records the Zanzibar source register.
