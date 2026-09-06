# Vendor and Event API Completion Evidence

## Scope implemented

The backend now provides public vendor discovery, vendor detail, vendor application submission, event discovery, event detail, and event date/category filtering.

### Vendor endpoints

- `GET /api/v1/vendors`
  - stable pagination
  - case-insensitive `area` filter
  - escaped text `search` across name, description, and area
  - only `approved` vendor records are publicly returned
- `GET /api/v1/vendors/{vendor_id}`
  - returns approved vendor detail
  - pending/rejected or missing vendors return the shared `404` response
- `POST /api/v1/vendors/applications`
  - validates the application payload and email
  - normalizes the applicant email
  - stores the application as `pending`
  - does not expose the pending vendor through public discovery
  - duplicate registered email returns `409 conflict`

### Event endpoints

- `GET /api/v1/events`
  - stable pagination
  - text `search`
  - case-insensitive `category` filtering
  - inclusive `date_from` / `date_to` range filtering
  - multi-day events are included when they overlap the requested date range
  - optional `vendor_id` and `attraction_id` filtering
- `GET /api/v1/events/{event_id}`
  - returns full event detail
  - missing event returns the shared `404` response

## Persistence and migration evidence

Migration `c9e0f1a2b3d4` adds:

- `vendors.application_status`, defaulting existing vendors to `approved`
- vendor application status constraint and discovery indexes
- `events.category`, defaulting existing events to `General`
- event category constraint and category/date discovery indexes

The migration was verified from an empty SQLite database through `alembic upgrade head`; the resulting Alembic head is `c9e0f1a2b3d4` and the expected vendor/event columns and indexes are present.

## Automated verification

Backend regression command:

```bash
python -m pytest -q
```

Result after implementation:

```text
118 passed
```

Coverage added for:

- vendor public list and filtering
- public vendor detail
- hiding pending applications
- successful vendor application submission
- duplicate vendor application email
- invalid vendor application email
- event pagination/order
- event category filtering
- event date-range overlap filtering
- event single-day filtering
- event search and relationship filters
- invalid event date ranges
- event detail and missing-event behavior
- OpenAPI path/parameter/response contracts

## Dependency note

The supplied repository does not contain a record for task `P2-W05-03`, so its reviewer acceptance cannot be independently proven from the ZIP. This implementation does not alter or claim that prerequisite's acceptance; reviewer evidence for `P2-W05-03` should remain the gate used by the project workflow before this dependent task is formally accepted.
