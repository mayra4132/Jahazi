"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Validated application settings."""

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

    # Keep MySQL as the project database.
    database_url: str = Field(
        default=(
            "mysql+mysqlconnector://root:change-me"
            "@localhost:3306/jahazi_attraction_db"
        ),
        validation_alias=AliasChoices(
            "DATABASE_URL",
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
        default="unsafe-development-secret",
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

    cors_origins: list[str] = Field(
        default=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://localhost:8080",
        ],
        validation_alias=AliasChoices(
            "CORS_ORIGINS",
        ),
    )

    git_commit: str = Field(
        default="unknown",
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

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        """Allow CORS origins as either a list or comma-separated string."""

        if isinstance(value, str):
            return [
                origin.strip()
                for origin in value.split(",")
                if origin.strip()
            ]

        return value


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings object."""

    return Settings()


settings = get_settings()