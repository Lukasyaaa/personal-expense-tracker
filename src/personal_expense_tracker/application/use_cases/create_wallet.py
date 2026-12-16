from uuid import UUID

from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    UserRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.exceptions import EntityNotFoundError
from personal_expense_tracker.domain.models import Wallet


class CreateWalletUseCase:
    """Сценарій створення фінансового гаманця."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)
        self._wallets = WalletRepository(session)

    def execute(
        self,
        owner_id: UUID,
        name: str,
        currency: str = "UAH",
    ) -> Wallet:
        """Створює гаманець для наявного користувача."""
        try:
            user = self._users.get_by_id(owner_id)

            if user is None:
                raise EntityNotFoundError(
                    "Користувача для створення гаманця не знайдено."
                )

            wallet = Wallet(
                owner_id=user.id,
                name=name,
                currency=currency,
            )
            self._wallets.add(wallet)
            self._session.commit()
            return wallet

        except Exception:
            self._session.rollback()
            raise
