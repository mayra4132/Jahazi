"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated
from urllib.parse import quote

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(
        default="Jahazi API",
        validation_alias=AliasChoices(
            "APP_NAME",
        ),
    )

    app_version: str = Field(
        default="0.2.0",
        validation_alias=AliasChoices(
            "APP_VERSION",
        ),
    )

    environment: str = Field(
        default="development",
        validation_alias=AliasChoices(
            "ENVIRONMENT",
            "APP_ENV",
        ),
    )

    debug: bool = Field(
        default=True,
        validation_alias=AliasChoices(
            "APP_DEBUG",
        ),
    )

    api_prefix: str = Field(
        default="/api/v1",
        validation_alias=AliasChoices(
            "API_PREFIX",
            "API_V1_PREFIX",
        ),
    )

    database_url: str = Field(
        default="",
        validation_alias=AliasChoices(
            "DATABASE_URL",
        ),
    )

    db_host: str = Field(
        default="db",
        validation_alias=AliasChoices(
            "DB_HOST",
        ),
    )

    db_port: int = Field(
        default=5432,
        validation_alias=AliasChoices(
            "DB_PORT",
        ),
    )

    db_name: str = Field(
        default="jahazi",
        validation_alias=AliasChoices(
            "DB_NAME",
            "POSTGRES_DB",
        ),
    )

    db_user: str = Field(
        default="jahazi",
        validation_alias=AliasChoices(
            "DB_USER",
            "POSTGRES_USER",
        ),
    )

    db_password: str = Field(
        default="jahazi_password",
        validation_alias=AliasChoices(
            "DB_PASSWORD",
            "POSTGRES_PASSWORD",
        ),
    )

    test_database_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "TEST_DATABASE_URL",
        ),
    )

    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices(
            "LOG_LEVEL",
        ),
    )

    auth_secret_key: str = Field(
        default="jahazi-local-development-secret",
        validation_alias=AliasChoices(
            "JAHAZI_AUTH_SECRET_KEY",
            "AUTH_SECRET_KEY",
            "JWT_SECRET_KEY",
        ),
    )

    jwt_algorithm: str = Field(
        default="HS256",
        validation_alias=AliasChoices(
            "JWT_ALGORITHM",
        ),
    )

    access_token_expire_minutes: int = Field(
        default=30,
        ge=1,
        validation_alias=AliasChoices(
            "JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES",
            "ACCESS_TOKEN_EXPIRE_MINUTES",
            "JWT_ACCESS_TOKEN_MINUTES",
        ),
    )

    refresh_token_expire_days: int = Field(
        default=7,
        ge=1,
        validation_alias=AliasChoices(
            "JAHAZI_REFRESH_TOKEN_EXPIRE_DAYS",
            "REFRESH_TOKEN_EXPIRE_DAYS",
            "JWT_REFRESH_TOKEN_DAYS",
        ),
    )

    admin_emails: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        validation_alias=AliasChoices(
            "JAHAZI_ADMIN_EMAILS",
            "ADMIN_EMAILS",
        ),
    )

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default=[
            "http://localhost:3001",
            "http://127.0.0.1:3001",
            "http://localhost:3002",
            "http://127.0.0.1:3002",
        ],
        validation_alias=AliasChoices(
            "CORS_ORIGINS",
        ),
    )

    git_commit: str = Field(
        default="local-dev",
        validation_alias=AliasChoices(
            "GIT_COMMIT",
        ),
    )

    sentry_dsn: str = Field(
        default="",
        validation_alias=AliasChoices(
            "SENTRY_DSN",
        ),
    )

    sentry_traces_sample_rate: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        validation_alias=AliasChoices(
            "SENTRY_TRACES_SAMPLE_RATE",
        ),
    )

    docs_url: str = "/docs"
    redoc_url: str = "/redoc"
    openapi_url: str = "/openapi.json"

    @field_validator(
        "cors_origins",
        "admin_emails",
        mode="before",
    )
    @classmethod
    def parse_comma_separated_list(cls, value):
        """Parse comma-separated list settings."""

        if isinstance(value, str):
            return [
                origin.strip()
                for origin in value.split(",")
                if origin.strip()
            ]

        return value

    @field_validator("admin_emails")
    @classmethod
    def normalize_admin_emails(cls, value: list[str]) -> list[str]:
        """Normalize configured administrator identities."""

        return sorted({email.strip().casefold() for email in value if email.strip()})

    @model_validator(mode="after")
    def build_database_url(self):
        """Build a PostgreSQL URL from DB_* settings when no full URL is set."""

        if self.database_url.strip():
            return self

        user = quote(self.db_user, safe="")
        password = quote(self.db_password, safe="")
        database = quote(self.db_name, safe="")
        self.database_url = (
            f"postgresql+psycopg://{user}:{password}"
            f"@{self.db_host}:{self.db_port}/{database}"
        )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()


settings = get_settings()
