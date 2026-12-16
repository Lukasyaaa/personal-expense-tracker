
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import (
    WalletMemberRecord,
)
from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.models import WalletMember


class WalletMemberRepository:
    """Репозиторій для отримання учасників спільних гаманців."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_by_wallet(self, wallet_id: UUID) -> list[WalletMember]:
        """Повертає учасників зазначеного гаманця."""
        statement = select(WalletMemberRecord).where(
            WalletMemberRecord.wallet_id == wallet_id
        )
        records = self._session.scalars(statement).all()

        return [
            WalletMember(
                wallet_id=record.wallet_id,
                user_id=record.user_id,
                role=WalletRole(record.role),
                id=record.id,
            )
            for record in records
        ]
