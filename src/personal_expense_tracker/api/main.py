
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from personal_expense_tracker.api.routes.auth import router as auth_router
from personal_expense_tracker.api.routes.categories import (
    router as categories_router,
)
from personal_expense_tracker.api.routes.health import router as health_router
from personal_expense_tracker.api.routes.wallets import router as wallets_router
from personal_expense_tracker.config import get_settings
from personal_expense_tracker.domain.exceptions import (
    AccessDeniedError,
    AuthenticationError,
    BusinessRuleViolationError,
    DomainValidationError,
    DuplicateUserError,
    EntityNotFoundError,
)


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

    @app.exception_handler(AuthenticationError)
    async def handle_authentication_error(
        request: Request,
        error: AuthenticationError,
    ) -> JSONResponse:
        """Перетворює помилки автентифікації на HTTP 401."""
        return JSONResponse(
            status_code=401,
            content={"detail": str(error)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(DomainValidationError)
    async def handle_domain_validation_error(
        request: Request,
        error: DomainValidationError,
    ) -> JSONResponse:
        """Перетворює помилки доменної валідації на HTTP 422."""
        return JSONResponse(
            status_code=422,
            content={"detail": str(error)},
        )

    @app.exception_handler(DuplicateUserError)
    async def handle_duplicate_user_error(
        request: Request,
        error: DuplicateUserError,
    ) -> JSONResponse:
        """Перетворює повторну реєстрацію на HTTP 409."""
        return JSONResponse(
            status_code=409,
            content={"detail": str(error)},
        )

    @app.exception_handler(AccessDeniedError)
    async def handle_access_denied_error(
        request: Request,
        error: AccessDeniedError,
    ) -> JSONResponse:
        """Перетворює помилки доступу на HTTP 403."""
        return JSONResponse(
            status_code=403,
            content={"detail": str(error)},
        )

    @app.exception_handler(EntityNotFoundError)
    async def handle_entity_not_found_error(
        request: Request,
        error: EntityNotFoundError,
    ) -> JSONResponse:
        """Перетворює відсутність сутності на HTTP 404."""
        return JSONResponse(
            status_code=404,
            content={"detail": str(error)},
        )

    @app.exception_handler(BusinessRuleViolationError)
    async def handle_business_rule_violation_error(
        request: Request,
        error: BusinessRuleViolationError,
    ) -> JSONResponse:
        """Перетворює порушення бізнес-правил на HTTP 409."""
        return JSONResponse(
            status_code=409,
            content={"detail": str(error)},
        )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(wallets_router)
    app.include_router(categories_router)

    return app


app = create_app()
