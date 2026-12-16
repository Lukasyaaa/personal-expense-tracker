from collections.abc import Iterator
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.session import get_session
from personal_expense_tracker.adapters.repositories import UserRepository
from personal_expense_tracker.application.security import decode_access_token
from personal_expense_tracker.domain.models import User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
)


def get_db_session() -> Iterator[Session]:
    """Надає сесію бази даних для HTTP-запиту."""
    yield from get_session()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: Session = Depends(get_db_session),
) -> User:
    """Перевіряє токен і повертає поточного користувача."""
    user_id: UUID | None = decode_access_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недійсний або прострочений токен.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = UserRepository(session).get_by_id(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Користувача не знайдено.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user