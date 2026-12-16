
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import BudgetRecord
from personal_expense_tracker.adapters.repositories.mappers import (
    budget_to_domain,
    budget_to_record,
)
from personal_expense_tracker.domain.models import Budget


class BudgetRepository:
    """Репозиторій для роботи з бюджетами."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, budget: Budget) -> Budget:
        """Додає бюджет до поточної транзакції БД."""
        self._session.add(budget_to_record(budget))
        self._session.flush()
        return budget

    def get_by_id(self, budget_id: UUID) -> Budget | None:
        """Знаходить бюджет за ідентифікатором."""
        statement = select(BudgetRecord).where(
            BudgetRecord.id == budget_id
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return budget_to_domain(record)

    def get_for_category_period(
        self,
        wallet_id: UUID,
        category_id: UUID,
        period_start: date,
        period_end: date,
    ) -> Budget | None:
        """Знаходить бюджет для категорії та конкретного періоду."""
        statement = select(BudgetRecord).where(
            BudgetRecord.wallet_id == wallet_id,
            BudgetRecord.category_id == category_id,
            BudgetRecord.period_start == period_start,
            BudgetRecord.period_end == period_end,
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return budget_to_domain(record)

    def list_by_wallet(self, wallet_id: UUID) -> list[Budget]:
        """Повертає всі бюджети зазначеного гаманця."""
        statement = (
            select(BudgetRecord)
            .where(BudgetRecord.wallet_id == wallet_id)
            .order_by(BudgetRecord.period_start.desc())
        )
        records = self._session.scalars(statement).all()

        return [budget_to_domain(record) for record in records]
