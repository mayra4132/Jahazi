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
