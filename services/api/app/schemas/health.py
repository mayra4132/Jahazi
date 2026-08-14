"""Response models for application health checks."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Application health response."""

    status: Literal["healthy", "ok"]
    application: str | None = None
    service: str | None = None
    version: str
    environment: str
    commit: str | None = None


class DatabaseHealthResponse(BaseModel):
    """Application and database health response."""

    status: Literal["healthy", "unhealthy"]
    application: str
    version: str
    environment: str
    database: Literal["connected", "unavailable"]