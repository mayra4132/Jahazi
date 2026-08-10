# Backend Lead Database Schema And ER Diagram

## Purpose

This document records the Phase 0 prototype database design for the backend
lead scope. The executable source of truth remains:

- SQLAlchemy models: `app/models/__init__.py`
- Initial migration: `alembic/versions/create_initial_database_schema.py`
- M1 hardening migration: `alembic/versions/m1_query_constraints.py`

## ER Diagram

```mermaid
erDiagram
    users ||--o{ favourites : saves
    users ||--o{ itineraries : owns
    vendors ||--o{ attractions : manages
    vendors ||--o{ events : organizes
    attractions ||--o{ favourites : saved_as
    attractions ||--o{ events : hosts
    attractions ||--o{ itinerary_items : scheduled_as
    events ||--o{ itinerary_items : scheduled_as
    itineraries ||--o{ itinerary_days : contains
    itinerary_days ||--o{ itinerary_items : contains

    users {
        varchar id PK
        varchar email UK
        varchar password_hash
        varchar full_name
        boolean is_active
        boolean is_verified
        datetime created_at
        datetime updated_at
    }

    vendors {
        varchar id PK
        varchar email UK
        varchar name
        text description
        varchar phone
        text website_url
        text address
        varchar area
        datetime created_at
        datetime updated_at
    }

    attractions {
        varchar id PK
        varchar vendor_id FK
        varchar name
        varchar slug UK
        varchar category
        varchar area
        numeric latitude
        numeric longitude
        varchar short_description
        text description
        varchar price_band
        text opening_info
        text image_url
        text video_url
        text source_url
        varchar source_name
        varchar source_identifier
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    events {
        varchar id PK
        varchar vendor_id FK
        varchar attraction_id FK
        varchar name
        numeric latitude
        numeric longitude
        text description
        varchar price_band
        text image_url
        text video_url
        text source_url
        varchar source_name
        varchar source_identifier
        datetime start_at
        datetime end_at
        datetime created_at
        datetime updated_at
    }

    favourites {
        varchar id PK
        varchar user_id FK
        varchar attraction_id FK
        datetime created_at
    }

    itineraries {
        varchar id PK
        varchar user_id FK
        varchar title
        text description
        date start_date
        date end_date
        enum status
        datetime created_at
        datetime updated_at
    }

    itinerary_days {
        varchar id PK
        varchar itinerary_id FK
        int day_number
        date date
        varchar title
        text notes
        datetime created_at
    }

    itinerary_items {
        varchar id PK
        varchar itinerary_day_id FK
        varchar attraction_id FK
        varchar event_id FK
        enum item_type
        varchar title
        int position
        time start_time
        time end_time
        text notes
        datetime created_at
    }

    source_records {
        varchar id PK
        enum entity_type
        varchar entity_id
        varchar source_name
        varchar source_identifier
        text source_url
        json raw_data
        datetime retrieved_at
        datetime last_checked_at
        varchar content_hash
        datetime created_at
    }
```

## Attraction Fields And Rules

Required fields for browse/detail:

- `id`: UUID string primary key.
- `name`: non-null and non-blank after M1.
- `slug`: non-null, unique, non-blank after M1.
- `category`: non-null and non-blank after M1.
- `area`: non-null and non-blank after M1.
- `is_active`: non-null boolean used by public list/detail queries.

Optional display and planning fields:

- `vendor_id`, `latitude`, `longitude`, `short_description`, `description`,
  `price_band`, `opening_info`, `image_url`, `video_url`, `source_url`,
  `source_name`, `source_identifier`.

Duplicate prevention:

- `UNIQUE(slug)` prevents duplicate public detail URLs.
- `UNIQUE(source_name, source_identifier)` prevents duplicate imported
  records from the processed dataset.

Query indexes:

- `ix_attractions_slug`: detail lookup by public slug if needed by frontend.
- `ix_attractions_name`: stable browse ordering and simple search support.
- `ix_attractions_category`, `ix_attractions_area`,
  `ix_attractions_category_area`: category and area filtering.
- `ix_attractions_active_category_area_name`: M1 physical-phone list journey,
  covering active records, category/area filters, and stable name/id ordering.
- `ix_attractions_coordinates`: future map and nearby queries.
- `ix_attractions_is_active`, `ix_attractions_created_at`,
  `ix_attractions_vendor_id`: status, operational, and relationship queries.

## Source Traceability

`source_records` stores retrieval metadata for attractions, events, and
vendors. M1 constrains `entity_id`, `source_name`, and `source_identifier` to
non-blank values and the detail API returns `source_identifier` for phone-side
traceability checks.
