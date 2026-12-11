"""Configuración de la aplicación, cargada desde `.env`."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "cambia-esta-clave-en-produccion-por-favor"
DEFAULT_FIRST_SUPERUSER_PASSWORD = "admin1234"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    APP_NAME: str = "fastapi-vue-starter"
    ENVIRONMENT: Literal["development", "staging", "production", "test"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = DEFAULT_SECRET_KEY
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RESET_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str = "sqlite:///./app.db"

    AUTH_MODE: Literal["jwt_cookie", "local_desktop"] = "jwt_cookie"

    ENABLE_EMAIL_FLOWS: bool = False
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_TLS: bool = True
    SMTP_FROM_EMAIL: str = "no-reply@example.com"
    SMTP_FROM_NAME: str = "FastAPI Vue Starter"

    FIRST_SUPERUSER_EMAIL: str = "admin@example.com"
    FIRST_SUPERUSER_PASSWORD: str = DEFAULT_FIRST_SUPERUSER_PASSWORD

    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_ATTEMPT_WINDOW_SECONDS: int = 300

    @field_validator("SECRET_KEY")
    @classmethod
    def _secret_key_min_length(cls, value: str) -> str:
        if len(value) < 16:
            raise ValueError("SECRET_KEY debe tener al menos 16 caracteres")
        return value

    @model_validator(mode="after")
    def _production_guards(self) -> Settings:
        if self.ENVIRONMENT != "production":
            return self
        if self.SECRET_KEY == DEFAULT_SECRET_KEY:
            raise ValueError("SECRET_KEY debe cambiarse antes de desplegar en producción")
        if self.FIRST_SUPERUSER_PASSWORD == DEFAULT_FIRST_SUPERUSER_PASSWORD:
            raise ValueError(
                "FIRST_SUPERUSER_PASSWORD debe cambiarse antes de desplegar en producción"
            )
        if self.AUTH_MODE == "local_desktop":
            raise ValueError("AUTH_MODE=local_desktop no está permitido en producción")
        return self

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
