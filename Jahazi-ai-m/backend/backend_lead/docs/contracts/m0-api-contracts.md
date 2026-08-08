# M0 API Contracts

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
  "password": "StrongPass123",
  "full_name": "Ahmad Mohamed"
}
```

Success returns bearer access and refresh tokens plus a public user object.

## Sign In

`POST /api/v1/auth/sign-in`

```json
{
  "email": "traveller@example.com",
  "password": "StrongPass123"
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

## Attraction List

`GET /api/v1/attractions?page=1&page_size=20&search=beach&category=Beach&area=Nungwi`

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

## Attraction Detail

`GET /api/v1/attractions/{attraction_id}`

Success returns the public attraction detail fields:

```json
{
  "id": "uuid",
  "name": "Stone Town",
  "slug": "stone-town",
  "category": "Historical Area",
  "area": "Zanzibar City",
  "short_description": "Historic centre of Zanzibar City.",
  "image_url": null,
  "price_band": "low",
  "is_active": true,
  "description": "Long-form attraction details.",
  "latitude": null,
  "longitude": null,
  "opening_info": null,
  "video_url": null,
  "source_url": null,
  "source_name": "Jahazi local tourism dataset",
  "source_identifier": "1"
}
```
