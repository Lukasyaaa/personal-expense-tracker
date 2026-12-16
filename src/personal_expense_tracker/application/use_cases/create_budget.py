
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    BudgetRepository,
    CategoryRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.exceptions import (
    BusinessRuleViolationError,
    EntityNotFoundError,
)
from personal_expense_tracker.domain.models import Budget
from personal_expense_tracker.services import (
    require_wallet_access,
    validate_budget_category,
)


class CreateBudgetUseCase:
    """Сценарій встановлення бюджету для категорії витрат."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._wallets = WalletRepository(session)
        self._members = WalletMemberRepository(session)
        self._categories = CategoryRepository(session)
        self._budgets = BudgetRepository(session)

    def execute(
        self,
        wallet_id: UUID,
        user_id: UUID,
        category_id: UUID,
        limit_amount: Decimal,
        period_start: date,
        period_end: date,
    ) -> Budget:
        """Перевіряє умови та створює бюджет."""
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

            budget = Budget(
                wallet_id=wallet_id,
                category_id=category_id,
                limit_amount=limit_amount,
                period_start=period_start,
                period_end=period_end,
            )

            validate_budget_category(budget, category)

            existing_budget = self._budgets.get_for_category_period(
                wallet_id=wallet_id,
                category_id=category_id,
                period_start=period_start,
                period_end=period_end,
            )

            if existing_budget is not None:
                raise BusinessRuleViolationError(
                    "Для цієї категорії та періоду бюджет уже існує."
                )

            self._budgets.add(budget)
            self._session.commit()
            return budget

        except IntegrityError as error:
            self._session.rollback()
            raise BusinessRuleViolationError(
                "Не вдалося створити бюджет. "
                "Перевірте категорію та бюджетний період."
            ) from error
        except Exception:
            self._session.rollback()
            raise
