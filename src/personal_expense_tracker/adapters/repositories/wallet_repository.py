
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import (
    WalletMemberRecord,
    WalletRecord,
)
from personal_expense_tracker.adapters.repositories.mappers import (
    wallet_to_domain,
    wallet_to_record,
)
from personal_expense_tracker.domain.models import Wallet


class WalletRepository:
    """Репозиторій для роботи з фінансовими гаманцями."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, wallet: Wallet) -> Wallet:
        """Додає гаманець до поточної транзакції."""
        self._session.add(wallet_to_record(wallet))
        self._session.flush()
        return wallet

    def get_by_id(self, wallet_id: UUID) -> Wallet | None:
        """Знаходить гаманець за ідентифікатором."""
        statement = select(WalletRecord).where(
            WalletRecord.id == wallet_id
        )
        record = self._session.scalar(statement)

        if record is None:
            return None

        return wallet_to_domain(record)

    def list_for_user(self, user_id: UUID) -> list[Wallet]:
        """Повертає гаманці, доступні користувачу."""
        statement = (
            select(WalletRecord)
            .outerjoin(
                WalletMemberRecord,
                WalletMemberRecord.wallet_id == WalletRecord.id,
            )
            .where(
                or_(
                    WalletRecord.owner_id == user_id,
                    WalletMemberRecord.user_id == user_id,
                )
            )
            .distinct()
            .order_by(WalletRecord.name)
        )

        records = self._session.scalars(statement).all()
        return [wallet_to_domain(record) for record in records]
