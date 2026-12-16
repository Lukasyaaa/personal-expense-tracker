
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import UserRepository
from personal_expense_tracker.application.security import hash_password
from personal_expense_tracker.domain.exceptions import (
    DomainValidationError,
    DuplicateUserError,
)
from personal_expense_tracker.domain.models import User


class RegisterUserUseCase:
    """Сценарій реєстрації нового користувача."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)

    def execute(self, email: str, password: str) -> User:
        """Перевіряє дані та реєструє нового користувача."""
        normalized_email = email.strip().lower()

        if (
            not normalized_email
            or "@" not in normalized_email
            or normalized_email.count("@") != 1
            or any(character.isspace() for character in normalized_email)
        ):
            raise DomainValidationError(
                "Введіть коректну електронну адресу."
            )

        if len(password) < 8:
            raise DomainValidationError(
                "Пароль має містити щонайменше 8 символів."
            )

        try:
            if self._users.get_by_email(normalized_email) is not None:
                raise DuplicateUserError(
                    "Користувач із такою електронною адресою вже існує."
                )

            user = User(
                email=normalized_email,
                password_hash=hash_password(password),
            )
            self._users.add(user)
            self._session.commit()
            return user

        except IntegrityError as error:
            self._session.rollback()
            raise DuplicateUserError(
                "Користувач із такою електронною адресою вже існує."
            ) from error
        except Exception:
            self._session.rollback()
            raise
