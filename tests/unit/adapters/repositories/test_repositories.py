
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.base import Base
from personal_expense_tracker.adapters.database.models import WalletMemberRecord
from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    UserRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.models import Category, User, Wallet


@pytest.fixture
def session() -> Iterator[Session]:
    """Створює ізольовану тестову базу даних."""
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as db_session:
        yield db_session

    engine.dispose()


def test_user_repository_add_and_get(session: Session) -> None:
    repository = UserRepository(session)
    user = User(
        email="  TEST@example.com ",
        password_hash="hashed-password",
    )

    repository.add(user)

    found_by_id = repository.get_by_id(user.id)
    found_by_email = repository.get_by_email("test@example.com")

    assert found_by_id is not None
    assert found_by_email is not None
    assert found_by_id.id == user.id
    assert found_by_email.email == "test@example.com"
    assert found_by_id.password_hash == "hashed-password"


def test_user_repository_returns_none_for_missing_user(
    session: Session,
) -> None:
    repository = UserRepository(session)

    assert repository.get_by_id(uuid4()) is None
    assert repository.get_by_email("missing@example.com") is None


def test_wallet_repository_add_and_get(session: Session) -> None:
    user_repository = UserRepository(session)
    wallet_repository = WalletRepository(session)

    owner = User(
        email="owner@example.com",
        password_hash="hashed-password",
    )
    user_repository.add(owner)

    wallet = Wallet(
        owner_id=owner.id,
        name="Основний гаманець",
        currency="UAH",
    )
    wallet_repository.add(wallet)

    found = wallet_repository.get_by_id(wallet.id)

    assert found is not None
    assert found.id == wallet.id
    assert found.owner_id == owner.id
    assert found.name == "Основний гаманець"
    assert found.currency == "UAH"


def test_wallet_repository_lists_owned_and_shared_wallets(
    session: Session,
) -> None:
    user_repository = UserRepository(session)
    wallet_repository = WalletRepository(session)

    owner = User(
        email="owner@example.com",
        password_hash="hashed-password",
    )
    member = User(
        email="member@example.com",
        password_hash="hashed-password",
    )
    another_user = User(
        email="another@example.com",
        password_hash="hashed-password",
    )

    user_repository.add(owner)
    user_repository.add(member)
    user_repository.add(another_user)

    owned_wallet = Wallet(
        owner_id=owner.id,
        name="Власний гаманець",
    )
    shared_wallet = Wallet(
        owner_id=another_user.id,
        name="Спільний гаманець",
    )

    wallet_repository.add(owned_wallet)
    wallet_repository.add(shared_wallet)

    session.add(
        WalletMemberRecord(
            wallet_id=shared_wallet.id,
            user_id=member.id,
            role="editor",
        )
    )
    session.flush()

    owner_wallets = wallet_repository.list_for_user(owner.id)
    member_wallets = wallet_repository.list_for_user(member.id)

    assert [wallet.id for wallet in owner_wallets] == [owned_wallet.id]
    assert [wallet.id for wallet in member_wallets] == [shared_wallet.id]


def test_category_repository_add_and_get(session: Session) -> None:
    user_repository = UserRepository(session)
    wallet_repository = WalletRepository(session)
    category_repository = CategoryRepository(session)

    owner = User(
        email="owner@example.com",
        password_hash="hashed-password",
    )
    user_repository.add(owner)

    wallet = Wallet(owner_id=owner.id, name="Основний гаманець")
    wallet_repository.add(wallet)

    category = Category(
        wallet_id=wallet.id,
        name="Продукти",
        type=TransactionType.EXPENSE,
    )
    category_repository.add(category)

    found = category_repository.get_by_id(category.id)

    assert found is not None
    assert found.id == category.id
    assert found.wallet_id == wallet.id
    assert found.name == "Продукти"
    assert found.type == TransactionType.EXPENSE


def test_category_repository_filters_by_transaction_type(
    session: Session,
) -> None:
    user_repository = UserRepository(session)
    wallet_repository = WalletRepository(session)
    category_repository = CategoryRepository(session)

    owner = User(
        email="owner@example.com",
        password_hash="hashed-password",
    )
    user_repository.add(owner)

    wallet = Wallet(owner_id=owner.id, name="Основний гаманець")
    wallet_repository.add(wallet)

    categories = [
        Category(
            wallet_id=wallet.id,
            name="Зарплата",
            type=TransactionType.INCOME,
        ),
        Category(
            wallet_id=wallet.id,
            name="Продукти",
            type=TransactionType.EXPENSE,
        ),
        Category(
            wallet_id=wallet.id,
            name="Транспорт",
            type=TransactionType.EXPENSE,
        ),
    ]

    for category in categories:
        category_repository.add(category)

    expenses = category_repository.list_by_wallet(
        wallet.id,
        TransactionType.EXPENSE,
    )
    incomes = category_repository.list_by_wallet(
        wallet.id,
        TransactionType.INCOME,
    )
    all_categories = category_repository.list_by_wallet(wallet.id)

    assert [category.name for category in expenses] == [
        "Продукти",
        "Транспорт",
    ]
    assert [category.name for category in incomes] == ["Зарплата"]
    assert len(all_categories) == 3


def test_category_repository_returns_none_for_missing_category(
    session: Session,
) -> None:
    repository = CategoryRepository(session)

    assert repository.get_by_id(uuid4()) is None
