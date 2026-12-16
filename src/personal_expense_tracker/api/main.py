
from fastapi import FastAPI

from personal_expense_tracker.api.routes.health import router as health_router
from personal_expense_tracker.config import get_settings


def create_app() -> FastAPI:
    """Створює та налаштовує FastAPI-застосунок."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        description=(
            "REST API для керування особистими фінансами, "
            "транзакціями, бюджетами та імпортом банківських виписок."
        ),
    )

    app.include_router(health_router)

    return app


app = create_app()
