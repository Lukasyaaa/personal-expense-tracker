
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import TransactionType, WalletRole
from personal_expense_tracker.domain.exceptions import (
    BusinessRuleViolationError,
    EntityNotFoundError,
)
from personal_expense_tracker.domain.models import Category
from personal_expense_tracker.services import require_wallet_access


class CreateCategoryUseCase:
    """Сценарій створення категорії доходів або витрат."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._wallets = WalletRepository(session)
        self._members = WalletMemberRepository(session)
        self._categories = CategoryRepository(session)

    def execute(
        self,
        wallet_id: UUID,
        user_id: UUID,
        name: str,
        transaction_type: TransactionType,
    ) -> Category:
        """Створює категорію за наявності прав власника або редактора."""
        try:
            wallet = self._wallets.get_by_id(wallet_id)

            if wallet is None:
                raise EntityNotFoundError("Гаманець не знайдено.")

            members = self._members.list_by_wallet(wallet_id)

            require_wallet_access(
                wallet=wallet,
                user_id=user_id,
                members=members,
                required_role=WalletRole.EDITOR,
            )

            normalized_name = name.strip()

            existing_categories = self._categories.list_by_wallet(wallet_id)
            if any(
                category.name.casefold() == normalized_name.casefold()
                for category in existing_categories
            ):
                raise BusinessRuleViolationError(
                    "Категорія з такою назвою вже існує."
                )

            category = Category(
                wallet_id=wallet_id,
                name=normalized_name,
                type=transaction_type,
            )
            self._categories.add(category)
            self._session.commit()
            return category

        except IntegrityError as error:
            self._session.rollback()
            raise BusinessRuleViolationError(
                "Не вдалося створити категорію. "
                "Перевірте її назву та гаманець."
            ) from error
        except Exception:
            self._session.rollback()
            raise
