# M0/M1 API Contracts

Base URL for versioned endpoints:

```text
/api/v1
```

Shared error shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": [],
    "request_id": "request-id"
  }
}
```

## Health

`GET /health`

Success returns application status, version and environment.

## Register

`POST /api/v1/auth/register`

```json
{
  "email": "traveller@example.com",
  "password": "StrongPass123!",
  "full_name": "Ahmad Mohamed"
}
```

Success returns bearer access and refresh tokens plus a public user object.

## Sign In

`POST /api/v1/auth/sign-in`

```json
{
  "email": "traveller@example.com",
  "password": "StrongPass123!"
}
```

Success body matches the registration token response.

## Refresh

`POST /api/v1/auth/refresh`

```json
{
  "refresh_token": "refresh-token-issued-at-sign-in"
}
```

Success returns a new bearer access token.

## Attraction Search and Filters

`GET /api/v1/attractions`

Supported query parameters:

- `page` (default `1`) and `page_size` (default `20`, maximum `100`)
- `search` — case-insensitive text search over name and discovery text
- `category` — case-insensitive exact category filter
- `area` — case-insensitive exact area filter
- `price_band` — case-insensitive exact price-band filter
- `min_latitude`, `max_latitude`, `min_longitude`, `max_longitude` — map viewport bounds
- `has_coordinates=true|false` — include only mapped/unmapped records

Examples:

```text
GET /api/v1/attractions?page=1&page_size=20&search=beach&category=Beach&area=Nungwi
GET /api/v1/attractions?price_band=mid&has_coordinates=true
GET /api/v1/attractions?min_latitude=-6.30&max_latitude=-6.00&min_longitude=39.10&max_longitude=39.25
```

Success:

```json
{
  "data": [],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 0,
    "total_pages": 0,
    "has_next": false,
    "has_previous": false
  }
}
```

Errors:

- `422 validation_error` for invalid page/page-size or coordinate ranges
- `503 database_unavailable` when the query cannot be completed

The discovery implementation executes one count query plus one bounded page query and has indexes for active/category/area/name, price-band, and coordinate filtering.

## Attraction Detail

`GET /api/v1/attractions/{attraction_id}`

`attraction_id` may be the stable attraction ID or slug.

Success returns all current public attraction detail fields:

```json
{
  "id": "uuid",
  "vendor_id": null,
  "name": "Stone Town",
  "slug": "stone-town",
  "category": "Historical Area",
  "area": "Zanzibar City",
  "short_description": "Historic centre of Zanzibar City.",
  "description": "Long-form attraction details.",
  "price_band": "low",
  "opening_info": null,
  "image_url": null,
  "video_url": null,
  "latitude": -6.1622,
  "longitude": 39.1921,
  "source_url": null,
  "source_name": "Jahazi local tourism dataset",
  "source_identifier": "1",
  "is_active": true,
  "created_at": "2026-08-22T12:00:00",
  "updated_at": "2026-08-22T12:00:00"
}
```

Errors:

- `404 not_found` when the attraction does not exist or is inactive
- `503 database_unavailable` on database failure

## Generated Itinerary Preview

`POST /api/v1/itineraries/generate`

This endpoint is deliberately **non-persistent**. It generates a preview from the recommendation path but does not create an itinerary row. A client or AI workflow must resolve real selectable records and use the authenticated persistence API below before anything is saved.

## Persisted Itineraries

All persistence and selection endpoints require:

```text
Authorization: Bearer <access_token>
```

The authenticated user ID is taken from the access token. A client cannot submit or override `user_id`.

### Create / save

`POST /api/v1/itineraries`

```json
{
  "title": "Zanzibar Weekend",
  "description": "Two-day plan",
  "start_date": "2026-09-01",
  "end_date": "2026-09-02",
  "status": "draft",
  "days": [
    {
      "day_number": 1,
      "date": "2026-09-01",
      "title": "Stone Town",
      "items": [
        {
          "item_type": "attraction",
          "title": "Visit Stone Town",
          "position": 1,
          "attraction_id": "uuid",
          "start_time": "09:00:00",
          "end_time": "11:00:00"
        }
      ]
    }
  ]
}
```

Rules enforced before persistence:

- day numbers are unique and positive
- positions are unique and positive within each day
- end dates/times cannot be before start dates/times
- `attraction` items require an active `attraction_id` and no `event_id`
- `event` items require an existing `event_id` and no `attraction_id`
- `transport`, `meal`, and `custom` items cannot attach attraction/event IDs
- invented, stale, or inactive attraction IDs are rejected with `422 invalid_itinerary_reference`

### List saved itineraries

`GET /api/v1/itineraries?page=1&page_size=20`

Returns only itineraries owned by the authenticated user, with pagination.

### Reopen

`GET /api/v1/itineraries/{itinerary_id}`

Returns the full owned itinerary with nested days/items. Missing and not-owned IDs both return `404 itinerary_not_found` to avoid exposing another user's record existence.

### Edit

`PATCH /api/v1/itineraries/{itinerary_id}`

Partially updates metadata. If `days` is supplied, the submitted day collection replaces the existing collection after validation.

### Replace

`PUT /api/v1/itineraries/{itinerary_id}`

Replaces editable itinerary metadata and the complete nested day/item collection.

### Delete

`DELETE /api/v1/itineraries/{itinerary_id}`

Returns `204 No Content` after deleting an itinerary owned by the authenticated user.

## Safe Itinerary Record Selection

`GET /api/v1/itineraries/selection/attractions?search=Stone&page=1&page_size=20`

Returns active attraction summaries only. This is the safe source for attraction IDs before persistence.

`GET /api/v1/itineraries/selection/events?search=Festival&page=1&page_size=20`

Returns bounded minimal event records for event selection.

## Event Publication And Administration

Public event discovery is limited to records where `is_published=true`:

- `GET /api/v1/events`
- `GET /api/v1/events/{event_id}`
- `GET /api/v1/itineraries/selection/events`
- persisted itinerary event validation

Hidden events therefore cannot be discovered, selected, or newly attached to a
saved itinerary.

Administrative event operations require a valid bearer token whose user email is
present in `ADMIN_EMAILS` or `JAHAZI_ADMIN_EMAILS`:

- `GET /api/v1/admin/events`
- `POST /api/v1/admin/events` — creates a hidden draft
- `GET /api/v1/admin/events/{event_id}`
- `PUT /api/v1/admin/events/{event_id}`
- `PATCH /api/v1/admin/events/{event_id}`
- `DELETE /api/v1/admin/events/{event_id}`
- `POST /api/v1/admin/events/{event_id}/publish`
- `POST /api/v1/admin/events/{event_id}/hide`

Publication state is intentionally not writable through ordinary create/update
payloads. This prevents accidental publication during a content correction.

## Manual Corrections

Authorized administrators may correct existing approved-schema fields only:

- `PATCH /api/v1/admin/events/{event_id}/corrections`
- `PATCH /api/v1/admin/attractions/{attraction_id}/corrections`
- `PATCH /api/v1/admin/vendors/{vendor_id}/corrections`

Correction payloads reject unknown fields. Existing uniqueness, coordinate,
relationship, and date rules continue to be enforced.

## Administrative Summary Statistics

`GET /api/v1/analytics/summary` requires administrator authorization and returns a
fixed count-only contract:

```json
{
  "attractions": {
    "total": 0,
    "active": 0,
    "hidden": 0
  },
  "events": {
    "total": 0,
    "published": 0,
    "hidden": 0,
    "upcoming_published": 0
  },
  "vendors": {
    "total": 0,
    "approved": 0,
    "pending": 0,
    "rejected": 0
  },
  "users": {
    "total": 0,
    "active": 0
  },
  "itineraries": {
    "total": 0
  }
}
```

The endpoint returns aggregate counts only and does not expose row-level user
activity.

## Recommendation Preview Contract

`POST /api/v1/itineraries/generate` keeps the existing endpoint and JSON field
names, but its OpenAPI response is now explicitly typed instead of exposing
arbitrary dictionaries. The response contract contains:

- `status`: `success` or `no_matches`
- `days[]` with typed activity fields
- `budget_summary` with total, known estimated cost, remaining budget,
  unknown-cost flag and optional warning
- optional `message`

No additional recommendation endpoint is introduced during the feature freeze.
