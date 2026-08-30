# Database Dictionary

## Database

- Engine: MySQL
- Character set: utf8mb4
- Collation: utf8mb4_unicode_ci
- Migration tool: Alembic
- ORM: SQLAlchemy

## users

Stores registered application users.

| Column | Type | Nullable | Key/index | Description |
|---|---|---:|---|---|
| id | VARCHAR(36) | No | Primary key | User UUID |
| email | VARCHAR(320) | No | Unique index | Login email |
| password_hash | VARCHAR(255) | No | â€” | Secure password hash |
| full_name | VARCHAR(150) | Yes | Index | User's display name |
| is_active | BOOLEAN | No | Index | Whether login is enabled |
| is_verified | BOOLEAN | No | â€” | Whether email is verified |
| created_at | DATETIME | No | Index | Creation timestamp |
| updated_at | DATETIME | No | â€” | Last update timestamp |

## vendors

Stores businesses and organisations connected to attractions and events. Public vendor discovery returns only records whose `application_status` is `approved`. Public vendor applications are stored as `pending` until a reviewer changes their status. Allowed values are `pending`, `approved`, and `rejected`.

Query support:

- `INDEX(application_status, area, name, id)` supports approved vendor discovery with stable ordering and area filtering.

## attractions

Stores tourism attractions.

M1 query support:

- `UNIQUE(slug)` prevents duplicate public detail URLs.
- `UNIQUE(source_name, source_identifier)` prevents duplicate imported
  records when the processed batch is loaded repeatedly.
- `INDEX(is_active, category, area, name, id)` supports the physical-phone
  browse journey: active records, optional category/area filters, stable
  name ordering, and deterministic pagination.
- Required browse/detail fields `name`, `slug`, `category`, and `area` are
  constrained to non-blank values.

## events

Stores events connected to vendors or attractions. Events include a non-blank `category` used by discovery filters; existing rows are migrated to `General`.

Query support:

- `INDEX(category, start_at, id)` supports category/date discovery with stable ordering.

## favourites

Connects users to saved attractions.

Duplicate protection:

`UNIQUE(user_id, attraction_id)`

## itineraries

Stores complete travel plans belonging to users. API ownership is always derived from the authenticated access token; clients cannot choose `user_id`. Read, edit and delete queries scope by both `itinerary_id` and `user_id`, returning the same not-found response for missing and non-owned records.

Persistence/query index:

`ix_itineraries_user_updated_id(user_id, updated_at, id)`

This supports the owner-scoped saved-itinerary list ordering and deterministic tie-breaking.

## itinerary_days

Stores individual days inside itineraries. On a nested itinerary replacement, existing child rows are removed before replacements are inserted to avoid transient unique-key collisions.

Duplicate protection:

`UNIQUE(itinerary_id, day_number)`

## itinerary_items

Stores scheduled attraction, event, transport, meal and custom items. API validation enforces record-reference rules before flush: attraction items use only active attraction IDs, event items use existing event IDs, and custom/meal/transport items cannot attach foreign attraction/event IDs.

Duplicate protection:

`UNIQUE(itinerary_day_id, position)`

## source_records

Stores external source metadata and data-retrieval history.

Duplicate protection:

`UNIQUE(entity_type, source_name, source_identifier)`

M1 traceability:

- `entity_id`, `source_name`, and `source_identifier` are constrained to
  non-blank values.
- The attraction detail API exposes `source_identifier` so a physical-phone
  detail view can be reconciled to the source record used by ingestion and
  embedding workflows.
