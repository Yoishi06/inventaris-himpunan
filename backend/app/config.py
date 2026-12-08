"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Environment-backed configuration with sensible defaults."""

    app_name: str = "HMTI Inventory"
    app_env: str = Field("local", alias="APP_ENV")
    debug: bool = Field(True, alias="APP_DEBUG")

    secret_key: str = Field("change-this-secret-key", alias="SECRET_KEY")
    jwt_secret_key: str = Field("change-this-jwt-secret", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(1440, alias="ACCESS_TOKEN_EXPIRE_MINUTES")

    database_url: str = Field(
        "mysql+aiomysql://root:password@localhost:3306/inventory", alias="DATABASE_URL"
    )

    cors_allowed_origins: List[str] = Field(
        ["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="CORS_ALLOWED_ORIGINS",
    )

    bcrypt_rounds: int = Field(12, alias="BCRYPT_ROUNDS")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
