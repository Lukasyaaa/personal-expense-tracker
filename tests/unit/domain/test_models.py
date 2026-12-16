
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
    TransactionType,
    WalletRole,
)
from personal_expense_tracker.domain.exceptions import DomainValidationError
from personal_expense_tracker.domain.models import (
    Budget,
    Category,
    ImportBatch,
    Tag,
    Transaction,
    TransactionTag,
    User,
    Wallet,
    WalletMember,
)


def test_user_normalizes_email() -> None:
    user = User(
        email="  USER@EXAMPLE.COM ",
        password_hash="hashed-password",
    )

    assert user.email == "user@example.com"
    assert user.id is not None
    assert user.created_at.tzinfo == UTC


def test_wallet_normalizes_currency() -> None:
    wallet = Wallet(
        owner_id=uuid4(),
        name="  Main wallet ",
        currency="uah",
    )

    assert wallet.name == "Main wallet"
    assert wallet.currency == "UAH"


def test_wallet_rejects_invalid_currency() -> None:
    with pytest.raises(DomainValidationError):
        Wallet(
            owner_id=uuid4(),
            name="Main wallet",
            currency="US",
        )


def test_wallet_member_rejects_owner_role() -> None:
    with pytest.raises(DomainValidationError):
        WalletMember(
            wallet_id=uuid4(),
            user_id=uuid4(),
            role=WalletRole.OWNER,
        )


def test_category_creation() -> None:
    category = Category(
        wallet_id=uuid4(),
        name="  Groceries ",
        type=TransactionType.EXPENSE,
    )

    assert category.name == "Groceries"
    assert category.type == TransactionType.EXPENSE


def test_transaction_creation() -> None:
    transaction = Transaction(
        wallet_id=uuid4(),
        category_id=uuid4(),
        amount=Decimal("1250.50"),
        type=TransactionType.EXPENSE,
        transaction_date=date(2026, 12, 16),
        description="  Food expenses ",
    )

    assert transaction.amount == Decimal("1250.50")
    assert transaction.description == "Food expenses"


@pytest.mark.parametrize(
    "amount",
    [
        Decimal("0"),
        Decimal("-10"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_transaction_rejects_invalid_amount(amount: Decimal) -> None:
    with pytest.raises(DomainValidationError):
        Transaction(
            wallet_id=uuid4(),
            category_id=uuid4(),
            amount=amount,
            type=TransactionType.EXPENSE,
            transaction_date=date(2026, 12, 16),
        )


def test_budget_creation() -> None:
    budget = Budget(
        wallet_id=uuid4(),
        category_id=uuid4(),
        limit_amount=Decimal("5000"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    assert budget.limit_amount == Decimal("5000")
    assert budget.period_start < budget.period_end


def test_budget_rejects_invalid_period() -> None:
    with pytest.raises(DomainValidationError):
        Budget(
            wallet_id=uuid4(),
            category_id=uuid4(),
            limit_amount=Decimal("5000"),
            period_start=date(2026, 12, 31),
            period_end=date(2026, 12, 1),
        )


def test_tag_creation() -> None:
    tag = Tag(
        wallet_id=uuid4(),
        name="  Important ",
    )

    assert tag.name == "Important"


def test_transaction_tag_creation() -> None:
    transaction_id = uuid4()
    tag_id = uuid4()

    relation = TransactionTag(
        transaction_id=transaction_id,
        tag_id=tag_id,
    )

    assert relation.transaction_id == transaction_id
    assert relation.tag_id == tag_id


def test_import_batch_creation() -> None:
    batch = ImportBatch(
        wallet_id=uuid4(),
        uploaded_by_user_id=uuid4(),
        file_name="statement.csv",
        file_format=ImportFileFormat.CSV,
        file_hash="a" * 64,
        total_records=10,
        imported_records=7,
        skipped_records=2,
        failed_records=1,
    )

    assert batch.status == ImportStatus.PENDING
    assert batch.total_records == 10
    assert batch.imported_records == 7


def test_import_batch_rejects_invalid_hash() -> None:
    with pytest.raises(DomainValidationError):
        ImportBatch(
            wallet_id=uuid4(),
            uploaded_by_user_id=uuid4(),
            file_name="statement.csv",
            file_format=ImportFileFormat.CSV,
            file_hash="invalid-hash",
        )


def test_import_batch_rejects_invalid_counters() -> None:
    with pytest.raises(DomainValidationError):
        ImportBatch(
            wallet_id=uuid4(),
            uploaded_by_user_id=uuid4(),
            file_name="statement.csv",
            file_format=ImportFileFormat.CSV,
            file_hash="a" * 64,
            total_records=5,
            imported_records=4,
            skipped_records=2,
        )


def test_user_rejects_naive_datetime() -> None:
    with pytest.raises(DomainValidationError):
        User(
            email="user@example.com",
            password_hash="hashed-password",
            created_at=datetime(2026, 12, 16),
        )
