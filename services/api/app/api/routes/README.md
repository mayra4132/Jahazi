# services/api/app/api/routes

Thin HTTP route handlers currently exposed by the approved backend surface:
`admin.py`, `analytics.py`, `assistant.py`, `attractions.py`, `authentication.py`,
`events.py`, `health.py`, `itineraries.py`, and `vendors.py`.

Business rules belong in `app/services`, not in route modules. Routes or schema
expansions that are not part of an approved task remain out of the API during the
feature freeze.
