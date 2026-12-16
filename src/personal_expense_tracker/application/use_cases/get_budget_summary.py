
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    BudgetRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.exceptions import EntityNotFoundError
from personal_expense_tracker.domain.models import Budget
from personal_expense_tracker.services import (
    calculate_budget_remaining,
    calculate_budget_usage,
    is_budget_exceeded,
    require_wallet_access,
)


@dataclass(frozen=True)
class BudgetSummary:
    """Містить результати розрахунку використання бюджету."""

    budget: Budget
    spent_amount: Decimal
    remaining_amount: Decimal
    is_exceeded: bool


class GetBudgetSummaryUseCase:
    """Сценарій отримання інформації про використання бюджету."""

    def __init__(self, session: Session) -> None:
        self._budgets = BudgetRepository(session)
        self._wallets = WalletRepository(session)
        self._members = WalletMemberRepository(session)
        self._transactions = TransactionRepository(session)

    def execute(
        self,
        budget_id: UUID,
        user_id: UUID,
    ) -> BudgetSummary:
        """Обчислює витрати, залишок і стан бюджету."""
        budget = self._budgets.get_by_id(budget_id)

        if budget is None:
            raise EntityNotFoundError("Бюджет не знайдено.")

        wallet = self._wallets.get_by_id(budget.wallet_id)

        if wallet is None:
            raise EntityNotFoundError("Гаманець бюджету не знайдено.")

        members = self._members.list_by_wallet(budget.wallet_id)

        require_wallet_access(
            wallet=wallet,
            user_id=user_id,
            members=members,
            required_role=WalletRole.VIEWER,
        )

        transactions = self._transactions.list_by_wallet(
            wallet_id=budget.wallet_id,
            category_id=budget.category_id,
            date_from=budget.period_start,
            date_to=budget.period_end,
        )

        spent_amount = calculate_budget_usage(budget, transactions)
        remaining_amount = calculate_budget_remaining(
            budget,
            transactions,
        )
        exceeded = is_budget_exceeded(budget, transactions)

        return BudgetSummary(
            budget=budget,
            spent_amount=spent_amount,
            remaining_amount=remaining_amount,
            is_exceeded=exceeded,
        )
