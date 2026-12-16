
from collections.abc import Generator

import pytest

from personal_expense_tracker.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Generator[None, None, None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()

def test_settings_use_default_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("APP_VERSION", raising=False)
    monkeypatch.delenv("DEBUG", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "Трекер особистих витрат"
    assert settings.app_version == "0.1.0"
    assert settings.debug is False
    assert "personal_expense_tracker" in settings.database_url


def test_settings_read_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "Тестовий застосунок")
    monkeypatch.setenv("APP_VERSION", "1.2.0")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Тестовий застосунок"
    assert settings.app_version == "1.2.0"
    assert settings.debug is True


def test_get_settings_returns_cached_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "Перший застосунок")

    first_settings = get_settings()

    monkeypatch.setenv("APP_NAME", "Другий застосунок")

    second_settings = get_settings()

    assert first_settings is second_settings
    assert second_settings.app_name == "Перший застосунок"
