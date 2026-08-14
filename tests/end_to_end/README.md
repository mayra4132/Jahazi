# tests/end_to_end

Cross-system end-to-end tests that exercise the deployed API directly, independent of the Flutter app or backend unit/integration suites (handbook §6.5).

- `postman_collection.json` — shared Postman/Bruno collection covering health, authentication and attractions
- `postman_environment.example.json` — example environment variables (no secrets; real environments are supplied locally, never committed)

This complements `apps/jahazi_app/integration_test/` (Flutter-driven end-to-end flows) and `services/api/tests/` (backend-only tests).
