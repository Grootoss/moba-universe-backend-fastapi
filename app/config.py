"""Application settings from environment."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Single source: project root `.env` (also works when cwd is backend/)
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://moba:moba@127.0.0.1:5432/mobauniverse"
    jwt_secret: str = Field(validation_alias="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 14
    cors_origins: str = "http://localhost:5173,https://mobauniverse.com"
    site_url: str = "https://mobauniverse.com"
    # Only used by scripts/seed.py when creating the first admin
    admin_password: str | None = None
    first_password: str | None = None
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "mail@mobauniverse.com"
    smtp_tls: bool = True
    imap_host: str = ""
    imap_port: int = 993
    imap_user: str = "mail@mobauniverse.com"
    imap_password: str = ""
    # Comma-separated. Empty means /admin is not limited by IP.
    admin_allow_ips: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
