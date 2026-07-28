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

Stores businesses and organisations connected to attractions and events.

## attractions

Stores tourism attractions.

## events

Stores events connected to vendors or attractions.

## favourites

Connects users to saved attractions.

Duplicate protection:

`UNIQUE(user_id, attraction_id)`

## itineraries

Stores complete travel plans belonging to users.

## itinerary_days

Stores individual days inside itineraries.

Duplicate protection:

`UNIQUE(itinerary_id, day_number)`

## itinerary_items

Stores scheduled attraction, event, transport, meal and custom items.

Duplicate protection:

`UNIQUE(itinerary_day_id, position)`

## source_records

Stores external source metadata and data-retrieval history.

Duplicate protection:

`UNIQUE(entity_type, source_name, source_identifier)`
