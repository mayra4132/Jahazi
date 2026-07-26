# Backend Developer
Authentication foundation for the Jahazi backend.

## What Is Included
- Password hashing with PBKDF2-HMAC-SHA256, random salt, and constant-time verification.
- JWT access-token creation and verification with explicit environment configuration.
- In-memory `UserRepository` interface for Phase 0 development.
- `AuthService` methods for registration and login.
- FastAPI routes for `/auth/register` and `/auth/login`.
- Unit tests for hashing, valid verification, invalid credentials, duplicate email handling, and plain-text password leakage.

