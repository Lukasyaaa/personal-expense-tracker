
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import TransactionType, WalletRole
from personal_expense_tracker.domain.exceptions import (
    DuplicateTransactionError,
    EntityNotFoundError,
)
from personal_expense_tracker.domain.models import Transaction
from personal_expense_tracker.services import (
    ensure_transaction_is_unique,
    require_wallet_access,
    validate_transaction_category,
)


class CreateTransactionUseCase:
    """Сценарій створення доходу або витрати."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._wallets = WalletRepository(session)
        self._members = WalletMemberRepository(session)
        self._categories = CategoryRepository(session)
        self._transactions = TransactionRepository(session)

    def execute(
        self,
        wallet_id: UUID,
        user_id: UUID,
        category_id: UUID,
        amount: Decimal,
        transaction_type: TransactionType,
        transaction_date: date,
        description: str = "",
        external_id: str | None = None,
        deduplication_key: str | None = None,
        import_batch_id: UUID | None = None,
    ) -> Transaction:
        """Перевіряє дані та створює фінансову операцію."""
        try:
            wallet = self._wallets.get_by_id(wallet_id)

            if wallet is None:
                raise EntityNotFoundError("Гаманець не знайдено.")

            category = self._categories.get_by_id(category_id)

            if category is None:
                raise EntityNotFoundError("Категорію не знайдено.")

            members = self._members.list_by_wallet(wallet_id)

            require_wallet_access(
                wallet=wallet,
                user_id=user_id,
                members=members,
                required_role=WalletRole.EDITOR,
            )

            transaction = Transaction(
                wallet_id=wallet_id,
                category_id=category_id,
                amount=amount,
                type=transaction_type,
                transaction_date=transaction_date,
                currency=wallet.currency,
                description=description,
                external_id=external_id,
                deduplication_key=deduplication_key,
                import_batch_id=import_batch_id,
            )

            validate_transaction_category(transaction, category)

            duplicate = self._transactions.find_duplicate(
                wallet_id=wallet_id,
                external_id=transaction.external_id,
                deduplication_key=transaction.deduplication_key,
            )

            ensure_transaction_is_unique(
                transaction,
                [duplicate] if duplicate is not None else [],
            )

            self._transactions.add(transaction)
            self._session.commit()
            return transaction

        except IntegrityError as error:
            self._session.rollback()
            raise DuplicateTransactionError(
                "Транзакція порушує обмеження унікальності або цілісності даних."
            ) from error
        except Exception:
            self._session.rollback()
            raise
