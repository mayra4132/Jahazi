"""Response models for application health checks."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Application health response."""

    status: Literal["healthy"]
    application: str
    version: str
    environment: str


class DatabaseHealthResponse(BaseModel):
    """Application and database health response."""

    status: Literal["healthy", "unhealthy"]
    application: str
    version: str
    environment: str
    database: Literal["connected", "unavailable"]