
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Зберігає налаштування застосунку."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Трекер особистих витрат"
    app_version: str = "0.1.0"
    debug: bool = False

    database_url: str = Field(
        default=(
            "postgresql+psycopg://postgres:postgres"
            "@localhost:5432/personal_expense_tracker"
        ),
        repr=False,
    )


@lru_cache
def get_settings() -> Settings:
    """Повертає кешовані налаштування застосунку."""
    return Settings()
