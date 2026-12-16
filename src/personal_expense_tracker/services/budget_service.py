
from collections.abc import Iterable
from decimal import Decimal

from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.exceptions import BusinessRuleViolationError
from personal_expense_tracker.domain.models import Budget, Category, Transaction


def validate_budget_category(budget: Budget, category: Category) -> None:
    """Перевіряє, чи можна призначити категорію бюджетові."""
    if budget.wallet_id != category.wallet_id:
        raise BusinessRuleViolationError(
            "Бюджет та категорія мають належати одному гаманцю."
        )

    if category.type != TransactionType.EXPENSE:
        raise BusinessRuleViolationError(
            "Бюджет можна створювати лише для категорії витрат."
        )


def calculate_budget_usage(
    budget: Budget,
    transactions: Iterable[Transaction],
) -> Decimal:
    """Обчислює суму витрат за категорією в межах бюджетного періоду."""
    total = Decimal("0")

    for transaction in transactions:
        if transaction.wallet_id != budget.wallet_id:
            continue

        if transaction.category_id != budget.category_id:
            continue

        if transaction.type != TransactionType.EXPENSE:
            continue

        if not budget.period_start <= transaction.transaction_date:
            continue

        if transaction.transaction_date > budget.period_end:
            continue

        total += transaction.amount

    return total


def is_budget_exceeded(
    budget: Budget,
    transactions: Iterable[Transaction],
) -> bool:
    """Перевіряє, чи перевищено встановлений бюджет."""
    return calculate_budget_usage(budget, transactions) > budget.limit_amount


def calculate_budget_remaining(
    budget: Budget,
    transactions: Iterable[Transaction],
) -> Decimal:
    """Обчислює залишок доступного бюджету."""
    remaining = budget.limit_amount - calculate_budget_usage(
        budget,
        transactions,
    )
    return max(remaining, Decimal("0"))
