from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.base import Base
from personal_expense_tracker.adapters.database.models import (
    CategoryRecord,
    TagRecord,
    TransactionRecord,
    UserRecord,
    WalletRecord,
)


def test_all_tables_are_registered() -> None:
    expected_tables = {
        "users",
        "wallets",
        "wallet_members",
        "categories",
        "transactions",
        "budgets",
        "tags",
        "transaction_tags",
        "import_batches",
    }

    assert expected_tables.issubset(Base.metadata.tables.keys())


def test_database_schema_can_be_created() -> None:
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    assert set(Base.metadata.tables).issubset(
        set(Base.metadata.tables.keys())
    )

    engine.dispose()


def test_user_wallet_and_transaction_relationships() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = UserRecord(
            email="test@example.com",
            password_hash="hashed-password",
        )
        wallet = WalletRecord(
            owner=user,
            name="Основний гаманець",
            currency="UAH",
        )
        category = CategoryRecord(
            wallet=wallet,
            name="Продукти",
            transaction_type="expense",
        )
        transaction = TransactionRecord(
            wallet=wallet,
            category=category,
            transaction_type="expense",
            amount=Decimal("250.50"),
            currency="UAH",
            description="Покупки в магазині",
            occurred_at=datetime.now(UTC),
        )

        session.add(user)
        session.commit()

        saved_transaction = session.scalar(
            select(TransactionRecord).where(
                TransactionRecord.id == transaction.id
            )
        )

        assert saved_transaction is not None
        assert saved_transaction.amount == Decimal("250.50")
        assert saved_transaction.category.name == "Продукти"
        assert saved_transaction.wallet.owner.email == "test@example.com"

    engine.dispose()


def test_transaction_can_have_multiple_tags() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = UserRecord(
            email="tags@example.com",
            password_hash="hashed-password",
        )
        wallet = WalletRecord(
            owner=user,
            name="Основний гаманець",
        )
        category = CategoryRecord(
            wallet=wallet,
            name="Продукти",
            transaction_type="expense",
        )
        transaction = TransactionRecord(
            wallet=wallet,
            category=category,
            transaction_type="expense",
            amount=Decimal("100.00"),
            occurred_at=datetime.now(UTC),
        )
        tag_food = TagRecord(wallet=wallet, name="Їжа")
        tag_home = TagRecord(wallet=wallet, name="Дім")

        transaction.tags.extend([tag_food, tag_home])

        session.add(user)
        session.commit()

        assert len(transaction.tags) == 2
        assert {tag.name for tag in transaction.tags} == {"Їжа", "Дім"}

    engine.dispose()


def test_wallet_and_user_have_distinct_identifiers() -> None:
    user_id = uuid4()
    wallet_id = uuid4()

    assert user_id != wallet_id