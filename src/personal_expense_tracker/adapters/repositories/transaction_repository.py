
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import TransactionRecord
from personal_expense_tracker.adapters.repositories.mappers import (
    transaction_to_domain,
    transaction_to_record,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.models import Transaction


class TransactionRepository:
    """Репозиторій для роботи з фінансовими транзакціями."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, transaction: Transaction) -> Transaction:
        """Додає транзакцію до поточної транзакції БД."""
        self._session.add(transaction_to_record(transaction))
        self._session.flush()
        return transaction

    def get_by_id(self, transaction_id: UUID) -> Transaction | None:
        """Знаходить транзакцію за ідентифікатором."""
        statement = select(TransactionRecord).where(
            TransactionRecord.id == transaction_id
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return transaction_to_domain(record)

    def find_duplicate(
        self,
        wallet_id: UUID,
        external_id: str | None,
        deduplication_key: str | None,
    ) -> Transaction | None:
        """Знаходить транзакцію з такими самими зовнішніми ідентифікаторами."""
        conditions = []

        if external_id:
            conditions.append(
                TransactionRecord.external_id == external_id
            )

        if deduplication_key:
            conditions.append(
                TransactionRecord.deduplication_key == deduplication_key
            )

        if not conditions:
            return None

        statement = (
            select(TransactionRecord)
            .where(
                TransactionRecord.wallet_id == wallet_id,
                or_(*conditions),
            )
            .limit(1)
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return transaction_to_domain(record)

    def list_by_wallet(
        self,
        wallet_id: UUID,
        *,
        category_id: UUID | None = None,
        transaction_type: TransactionType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Transaction]:
        """Повертає транзакції гаманця з необов'язковими фільтрами."""
        statement = select(TransactionRecord).where(
            TransactionRecord.wallet_id == wallet_id
        )

        if category_id is not None:
            statement = statement.where(
                TransactionRecord.category_id == category_id
            )

        if transaction_type is not None:
            statement = statement.where(
                TransactionRecord.transaction_type == transaction_type.value
            )

        if date_from is not None:
            start_datetime = datetime.combine(
                date_from,
                time.min,
                tzinfo=UTC,
            )
            statement = statement.where(
                TransactionRecord.occurred_at >= start_datetime
            )

        if date_to is not None:
            end_datetime = datetime.combine(
                date_to + timedelta(days=1),
                time.min,
                tzinfo=UTC,
            )
            statement = statement.where(
                TransactionRecord.occurred_at < end_datetime
            )

        statement = statement.order_by(
            TransactionRecord.occurred_at.desc()
        )
        records = self._session.scalars(statement).all()

        return [transaction_to_domain(record) for record in records]
