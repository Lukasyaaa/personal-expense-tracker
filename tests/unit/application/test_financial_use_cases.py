
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.base import Base
from personal_expense_tracker.adapters.database.models import WalletMemberRecord
from personal_expense_tracker.application.use_cases import (
    CreateBudgetUseCase,
    CreateCategoryUseCase,
    CreateTransactionUseCase,
    CreateWalletUseCase,
    GetBudgetSummaryUseCase,
    RegisterUserUseCase,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.exceptions import (
    AccessDeniedError,
    BusinessRuleViolationError,
    DuplicateTransactionError,
    EntityNotFoundError,
)


@pytest.fixture
def session() -> Iterator[Session]:
    """Створює ізольовану тестову базу даних."""
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as db_session:
        yield db_session

    engine.dispose()


def create_user(session: Session, email: str):
    """Створює тестового користувача."""
    return RegisterUserUseCase(session).execute(
        email,
        "secure-password",
    )


def create_wallet(session: Session, owner_id):
    """Створює тестовий гаманець."""
    return CreateWalletUseCase(session).execute(
        owner_id=owner_id,
        name="Тестовий гаманець",
    )


def create_category(
    session: Session,
    wallet_id,
    user_id,
    transaction_type: TransactionType = TransactionType.EXPENSE,
):
    """Створює тестову категорію."""
    return CreateCategoryUseCase(session).execute(
        wallet_id=wallet_id,
        user_id=user_id,
        name=(
            "Витрати"
            if transaction_type == TransactionType.EXPENSE
            else "Доходи"
        ),
        transaction_type=transaction_type,
    )


def test_owner_can_create_expense_transaction(session: Session) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(session, wallet.id, user.id)

    transaction = CreateTransactionUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=category.id,
        amount=Decimal("250.50"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=date(2026, 12, 10),
        description="Покупка продуктів",
    )

    assert transaction.wallet_id == wallet.id
    assert transaction.category_id == category.id
    assert transaction.amount == Decimal("250.50")
    assert transaction.currency == wallet.currency
    assert transaction.type == TransactionType.EXPENSE


def test_transaction_rejects_category_of_another_type(
    session: Session,
) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    income_category = create_category(
        session,
        wallet.id,
        user.id,
        TransactionType.INCOME,
    )

    with pytest.raises(BusinessRuleViolationError):
        CreateTransactionUseCase(session).execute(
            wallet_id=wallet.id,
            user_id=user.id,
            category_id=income_category.id,
            amount=Decimal("1000"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 12, 10),
        )


def test_transaction_rejects_duplicate_external_id(
    session: Session,
) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(session, wallet.id, user.id)
    use_case = CreateTransactionUseCase(session)

    arguments = {
        "wallet_id": wallet.id,
        "user_id": user.id,
        "category_id": category.id,
        "amount": Decimal("100"),
        "transaction_type": TransactionType.EXPENSE,
        "transaction_date": date(2026, 12, 10),
        "external_id": "bank-operation-001",
    }

    use_case.execute(**arguments)

    with pytest.raises(DuplicateTransactionError):
        use_case.execute(**arguments)


def test_viewer_cannot_create_transaction(session: Session) -> None:
    owner = create_user(session, "owner@example.com")
    viewer = create_user(session, "viewer@example.com")
    wallet = create_wallet(session, owner.id)
    category = create_category(session, wallet.id, owner.id)

    session.add(
        WalletMemberRecord(
            wallet_id=wallet.id,
            user_id=viewer.id,
            role="viewer",
        )
    )
    session.commit()

    with pytest.raises(AccessDeniedError):
        CreateTransactionUseCase(session).execute(
            wallet_id=wallet.id,
            user_id=viewer.id,
            category_id=category.id,
            amount=Decimal("100"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 12, 10),
        )


def test_transaction_rejects_missing_wallet(session: Session) -> None:
    user = create_user(session, "owner@example.com")

    with pytest.raises(EntityNotFoundError):
        CreateTransactionUseCase(session).execute(
            wallet_id=uuid4(),
            user_id=user.id,
            category_id=uuid4(),
            amount=Decimal("100"),
            transaction_type=TransactionType.EXPENSE,
            transaction_date=date(2026, 12, 10),
        )


def test_owner_can_create_budget(session: Session) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(session, wallet.id, user.id)

    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=category.id,
        limit_amount=Decimal("5000"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    assert budget.wallet_id == wallet.id
    assert budget.category_id == category.id
    assert budget.limit_amount == Decimal("5000")


def test_budget_rejects_income_category(session: Session) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(
        session,
        wallet.id,
        user.id,
        TransactionType.INCOME,
    )

    with pytest.raises(BusinessRuleViolationError):
        CreateBudgetUseCase(session).execute(
            wallet_id=wallet.id,
            user_id=user.id,
            category_id=category.id,
            limit_amount=Decimal("5000"),
            period_start=date(2026, 12, 1),
            period_end=date(2026, 12, 31),
        )


def test_budget_rejects_duplicate_period(session: Session) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(session, wallet.id, user.id)
    use_case = CreateBudgetUseCase(session)

    arguments = {
        "wallet_id": wallet.id,
        "user_id": user.id,
        "category_id": category.id,
        "limit_amount": Decimal("5000"),
        "period_start": date(2026, 12, 1),
        "period_end": date(2026, 12, 31),
    }

    use_case.execute(**arguments)

    with pytest.raises(BusinessRuleViolationError):
        use_case.execute(**arguments)


def test_viewer_can_read_budget_summary(session: Session) -> None:
    owner = create_user(session, "owner@example.com")
    viewer = create_user(session, "viewer@example.com")
    wallet = create_wallet(session, owner.id)
    category = create_category(session, wallet.id, owner.id)

    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=owner.id,
        category_id=category.id,
        limit_amount=Decimal("1000"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    session.add(
        WalletMemberRecord(
            wallet_id=wallet.id,
            user_id=viewer.id,
            role="viewer",
        )
    )
    session.commit()

    CreateTransactionUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=owner.id,
        category_id=category.id,
        amount=Decimal("300"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=date(2026, 12, 10),
    )

    summary = GetBudgetSummaryUseCase(session).execute(
        budget_id=budget.id,
        user_id=viewer.id,
    )

    assert summary.spent_amount == Decimal("300.00")
    assert summary.remaining_amount == Decimal("700.00")
    assert summary.is_exceeded is False


def test_budget_summary_detects_exceeded_limit(
    session: Session,
) -> None:
    user = create_user(session, "owner@example.com")
    wallet = create_wallet(session, user.id)
    category = create_category(session, wallet.id, user.id)

    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=category.id,
        limit_amount=Decimal("500"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    CreateTransactionUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=category.id,
        amount=Decimal("700"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=date(2026, 12, 15),
    )

    summary = GetBudgetSummaryUseCase(session).execute(
        budget_id=budget.id,
        user_id=user.id,
    )

    assert summary.spent_amount == Decimal("700.00")
    assert summary.remaining_amount == Decimal("0")
    assert summary.is_exceeded is True


def test_budget_summary_rejects_missing_budget(
    session: Session,
) -> None:
    user = create_user(session, "owner@example.com")

    with pytest.raises(EntityNotFoundError):
        GetBudgetSummaryUseCase(session).execute(
            budget_id=uuid4(),
            user_id=user.id,
        )


def test_non_member_cannot_read_budget_summary(
    session: Session,
) -> None:
    owner = create_user(session, "owner@example.com")
    outsider = create_user(session, "outsider@example.com")
    wallet = create_wallet(session, owner.id)
    category = create_category(session, wallet.id, owner.id)

    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=owner.id,
        category_id=category.id,
        limit_amount=Decimal("1000"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    with pytest.raises(AccessDeniedError):
        GetBudgetSummaryUseCase(session).execute(
            budget_id=budget.id,
            user_id=outsider.id,
        )
