import logging

from personal_expense_tracker.config import get_settings
from personal_expense_tracker.logging_config import configure_logging


def main() -> None:
    configure_logging()
    logger = logging.getLogger(__name__)

    settings = get_settings()

    logger.info(
        "Систему обліку особистих витрат запущено: %s, версія %s",
        settings.app_name,
        settings.app_version,
    )


if __name__ == "__main__":
    main()
