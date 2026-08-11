# JAHAZI structure audit

## Implemented and retained

The uploaded work contained a structured FastAPI backend plus a separate AI prototype. They have been consolidated into one backend at `services/api`.

Implemented areas retained and connected:

- FastAPI application factory and middleware
- API router and reusable database dependency
- Health and database-health routes
- Registration, sign-in and token refresh
- Attraction list/detail routes
- SQLAlchemy models for the existing domain schema
- Attraction and user repositories
- Request/response schemas
- Authentication business service
- AI provider abstraction with deterministic fake provider and optional Gemini provider
- AI embedding, retrieval and staging utilities
- Grounded assistant route connected to the attraction repository and provider abstraction
- Local-data itinerary generator and API route
- Alembic migrations
- Existing loader/scripts and database documentation
- Unit/integration tests
- Dockerfile and Docker Compose configuration

