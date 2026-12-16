
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.exceptions import BusinessRuleViolationError
from personal_expense_tracker.domain.models import Budget, Category, Transaction
from personal_expense_tracker.services.budget_service import (
    calculate_budget_remaining,
    calculate_budget_usage,
    is_budget_exceeded,
    validate_budget_category,
)


def make_budget(
    *,
    wallet_id=None,
    category_id=None,
    limit_amount=Decimal("1000"),
) -> Budget:
    return Budget(
        wallet_id=wallet_id or uuid4(),
        category_id=category_id or uuid4(),
        limit_amount=limit_amount,
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )


def make_transaction(
    budget: Budget,
    amount: str,
    transaction_date: date,
    transaction_type: TransactionType = TransactionType.EXPENSE,
) -> Transaction:
    return Transaction(
        wallet_id=budget.wallet_id,
        category_id=budget.category_id,
        amount=Decimal(amount),
        type=transaction_type,
        transaction_date=transaction_date,
    )


def test_valid_expense_category_for_budget() -> None:
    wallet_id = uuid4()
    category = Category(
        wallet_id=wallet_id,
        name="Food",
        type=TransactionType.EXPENSE,
    )
    budget = make_budget(
        wallet_id=wallet_id,
        category_id=category.id,
    )

    validate_budget_category(budget, category)


def test_budget_rejects_income_category() -> None:
    wallet_id = uuid4()
    category = Category(
        wallet_id=wallet_id,
        name="Salary",
        type=TransactionType.INCOME,
    )
    budget = make_budget(
        wallet_id=wallet_id,
        category_id=category.id,
    )

    with pytest.raises(BusinessRuleViolationError):
        validate_budget_category(budget, category)


def test_budget_rejects_category_from_another_wallet() -> None:
    category = Category(
        wallet_id=uuid4(),
        name="Food",
        type=TransactionType.EXPENSE,
    )
    budget = make_budget(category_id=category.id)

    with pytest.raises(BusinessRuleViolationError):
        validate_budget_category(budget, category)


def test_calculates_budget_usage() -> None:
    budget = make_budget()
    transactions = [
        make_transaction(budget, "200", date(2026, 12, 5)),
        make_transaction(budget, "300", date(2026, 12, 10)),
    ]

    assert calculate_budget_usage(budget, transactions) == Decimal("500")


def test_ignores_transactions_outside_period() -> None:
    budget = make_budget()
    transactions = [
        make_transaction(budget, "200", date(2026, 11, 30)),
        make_transaction(budget, "300", date(2026, 12, 10)),
        make_transaction(budget, "400", date(2027, 1, 1)),
    ]

    assert calculate_budget_usage(budget, transactions) == Decimal("300")


def test_ignores_income_transactions() -> None:
    budget = make_budget()
    transaction = make_transaction(
        budget,
        "500",
        date(2026, 12, 10),
        TransactionType.INCOME,
    )

    assert calculate_budget_usage(budget, [transaction]) == Decimal("0")


def test_detects_budget_overrun() -> None:
    budget = make_budget(limit_amount=Decimal("500"))
    transaction = make_transaction(budget, "600", date(2026, 12, 10))

    assert is_budget_exceeded(budget, [transaction])


def test_budget_is_not_exceeded_at_exact_limit() -> None:
    budget = make_budget(limit_amount=Decimal("500"))
    transaction = make_transaction(budget, "500", date(2026, 12, 10))

    assert not is_budget_exceeded(budget, [transaction])


def test_calculates_remaining_budget() -> None:
    budget = make_budget(limit_amount=Decimal("1000"))
    transaction = make_transaction(budget, "300", date(2026, 12, 10))

    assert calculate_budget_remaining(budget, [transaction]) == Decimal("700")


def test_remaining_budget_cannot_be_negative() -> None:
    budget = make_budget(limit_amount=Decimal("500"))
    transaction = make_transaction(budget, "700", date(2026, 12, 10))

    assert calculate_budget_remaining(budget, [transaction]) == Decimal("0")
