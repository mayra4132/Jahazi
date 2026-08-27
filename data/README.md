# data

Data workspace for the scraping and ingestion pipeline (handbook §6.5).

- `raw/` — untouched scraped snapshots (not committed; `.gitkeep` only)
- `interim/` — parsed, not-yet-normalized records (not committed; `.gitkeep` only)
- `processed/` — normalized, deduplicated, validated records ready to load (not committed; `.gitkeep` only)
- `seed/` — small, reviewed seed records that *are* committed: `demo_attractions.json`, `demo_events.json`, `demo_vendors.json`

Bulk raw, interim and processed tourism datasets are never committed to Git (handbook §7.4 prohibited commits). They are produced locally or on staging by the data pipeline in `services/data_pipeline`.
