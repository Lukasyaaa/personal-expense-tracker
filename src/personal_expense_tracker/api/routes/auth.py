from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.auth import (
    TokenResponse,
    UserRegisterRequest,
    UserResponse,
)
from personal_expense_tracker.application.use_cases import (
    LoginUserUseCase,
    RegisterUserUseCase,
)
from personal_expense_tracker.domain.models import User

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Автентифікація"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Реєстрація користувача",
)
def register_user(
    payload: UserRegisterRequest,
    session: Session = Depends(get_db_session),
) -> UserResponse:
    """Реєструє нового користувача."""
    user = RegisterUserUseCase(session).execute(
        email=payload.email,
        password=payload.password,
    )

    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вхід користувача",
)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_db_session),
) -> TokenResponse:
    """Автентифікує користувача та повертає токен доступу."""
    access_token = LoginUserUseCase(session).execute(
        email=form_data.username,
        password=form_data.password,
    )

    return TokenResponse(access_token=access_token)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Отримання профілю поточного користувача",
)
def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Повертає профіль автентифікованого користувача."""
    return UserResponse.model_validate(current_user)