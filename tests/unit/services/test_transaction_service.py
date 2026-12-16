
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.exceptions import (
    BusinessRuleViolationError,
    DuplicateTransactionError,
)
from personal_expense_tracker.domain.models import Category, Transaction
from personal_expense_tracker.services.transaction_service import (
    ensure_transaction_is_unique,
    is_duplicate_transaction,
    validate_transaction_category,
)


def make_transaction(
    *,
    wallet_id=None,
    category_id=None,
    external_id=None,
    deduplication_key=None,
) -> Transaction:
    return Transaction(
        wallet_id=wallet_id or uuid4(),
        category_id=category_id or uuid4(),
        amount=Decimal("100"),
        type=TransactionType.EXPENSE,
        transaction_date=date(2026, 12, 16),
        external_id=external_id,
        deduplication_key=deduplication_key,
    )


def test_valid_transaction_category() -> None:
    wallet_id = uuid4()
    category = Category(
        wallet_id=wallet_id,
        name="Food",
        type=TransactionType.EXPENSE,
    )
    transaction = make_transaction(
        wallet_id=wallet_id,
        category_id=category.id,
    )

    validate_transaction_category(transaction, category)


def test_transaction_rejects_category_of_another_type() -> None:
    wallet_id = uuid4()
    category = Category(
        wallet_id=wallet_id,
        name="Salary",
        type=TransactionType.INCOME,
    )
    transaction = make_transaction(
        wallet_id=wallet_id,
        category_id=category.id,
    )

    with pytest.raises(BusinessRuleViolationError):
        validate_transaction_category(transaction, category)


def test_transaction_rejects_category_from_another_wallet() -> None:
    category = Category(
        wallet_id=uuid4(),
        name="Food",
        type=TransactionType.EXPENSE,
    )
    transaction = make_transaction(category_id=category.id)

    with pytest.raises(BusinessRuleViolationError):
        validate_transaction_category(transaction, category)


def test_detects_duplicate_by_deduplication_key() -> None:
    key = "statement-record-001"
    transaction = make_transaction(deduplication_key=key)
    existing = make_transaction(
        wallet_id=transaction.wallet_id,
        deduplication_key=key,
    )

    assert is_duplicate_transaction(transaction, [existing])


def test_detects_duplicate_by_external_id() -> None:
    transaction = make_transaction(external_id="bank-123")
    existing = make_transaction(
        wallet_id=transaction.wallet_id,
        external_id="bank-123",
    )

    assert is_duplicate_transaction(transaction, [existing])


def test_does_not_detect_duplicate_in_another_wallet() -> None:
    transaction = make_transaction(external_id="bank-123")
    existing = make_transaction(external_id="bank-123")

    assert not is_duplicate_transaction(transaction, [existing])


def test_allows_unique_transaction() -> None:
    transaction = make_transaction()
    ensure_transaction_is_unique(transaction, [])


def test_rejects_duplicate_transaction() -> None:
    transaction = make_transaction(external_id="bank-123")
    existing = make_transaction(
        wallet_id=transaction.wallet_id,
        external_id="bank-123",
    )

    with pytest.raises(DuplicateTransactionError):
        ensure_transaction_is_unique(transaction, [existing])
