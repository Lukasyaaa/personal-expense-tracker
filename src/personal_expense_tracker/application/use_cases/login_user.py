from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import UserRepository
from personal_expense_tracker.application.security import (
    create_access_token,
    verify_password,
)
from personal_expense_tracker.domain.exceptions import AuthenticationError


class LoginUserUseCase:
    """Сценарій автентифікації користувача."""

    def __init__(self, session: Session) -> None:
        self._users = UserRepository(session)

    def execute(self, email: str, password: str) -> str:
        """Перевіряє облікові дані та повертає JWT."""
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)

        if user is None or not verify_password(
            password,
            user.password_hash,
        ):
            raise AuthenticationError(
                "Неправильна електронна адреса або пароль."
            )

        return create_access_token(user.id)