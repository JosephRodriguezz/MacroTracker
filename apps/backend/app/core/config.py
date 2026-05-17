from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "San Antonio Calorie Tracker API"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://satx_app:change-me@localhost:5432/satx_calorie_tracker"
    firecrawl_api_key: str | None = None
    firecrawl_api_url: str = "https://api.firecrawl.dev/v1/scrape"
    frontend_origin: str = "http://localhost:5173"
    local_user_email: str = "local-dev@example.invalid"
    log_level: str = "INFO"
    allowed_hosts: str = "*"
    security_headers_enabled: bool = True
    rate_limit_enabled: bool = True
    rate_limit_requests: int = Field(default=120, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)

    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), env_file_encoding="utf-8")

    @property
    def frontend_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origin.split(",") if origin.strip()]

    @property
    def trusted_hosts(self) -> list[str]:
        return [host.strip() for host in self.allowed_hosts.split(",") if host.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
