
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import CategoryRecord
from personal_expense_tracker.adapters.repositories.mappers import (
    category_to_domain,
    category_to_record,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.models import Category


class CategoryRepository:
    """Репозиторій для роботи з категоріями доходів і витрат."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, category: Category) -> Category:
        """Додає категорію до поточної транзакції."""
        self._session.add(category_to_record(category))
        self._session.flush()
        return category

    def get_by_id(self, category_id: UUID) -> Category | None:
        """Знаходить категорію за ідентифікатором."""
        statement = select(CategoryRecord).where(
            CategoryRecord.id == category_id
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return category_to_domain(record)

    def list_by_wallet(
        self,
        wallet_id: UUID,
        transaction_type: TransactionType | None = None,
    ) -> list[Category]:
        """Повертає категорії гаманця з необов'язковою фільтрацією."""
        statement = select(CategoryRecord).where(
            CategoryRecord.wallet_id == wallet_id
        )

        if transaction_type is not None:
            statement = statement.where(
                CategoryRecord.transaction_type == transaction_type.value
            )

        statement = statement.order_by(CategoryRecord.name)

        records = self._session.scalars(statement).all()
        return [category_to_domain(record) for record in records]
