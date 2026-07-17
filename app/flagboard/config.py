from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "flagboard"
    environment: str = "local"
    port: int = 8000
    database_url: str = "postgresql+psycopg://flagboard:flagboard@localhost:5433/flagboard"
    jwt_secret: str = "dev-only-insecure-jwt-secret"
    cookie_secure: bool = False
    jwt_expire_hours: int = 8
    seed_admin_email: str | None = None
    seed_admin_password: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
