
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import UserRecord
from personal_expense_tracker.adapters.repositories.mappers import (
    user_to_domain,
    user_to_record,
)
from personal_expense_tracker.domain.models import User


class UserRepository:
    """Репозиторій для роботи з користувачами."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        """Додає нового користувача до поточної транзакції."""
        self._session.add(user_to_record(user))
        self._session.flush()
        return user

    def get_by_id(self, user_id: UUID) -> User | None:
        """Знаходить користувача за ідентифікатором."""
        statement = select(UserRecord).where(UserRecord.id == user_id)
        record = self._session.scalar(statement)

        if record is None:
            return None

        return user_to_domain(record)

    def get_by_email(self, email: str) -> User | None:
        """Знаходить користувача за електронною адресою."""
        normalized_email = email.strip().lower()
        statement = select(UserRecord).where(
            UserRecord.email == normalized_email
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return user_to_domain(record)
