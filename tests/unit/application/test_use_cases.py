
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.base import Base
from personal_expense_tracker.adapters.database.models import WalletMemberRecord
from personal_expense_tracker.application.security import verify_password
from personal_expense_tracker.application.use_cases import (
    CreateCategoryUseCase,
    CreateWalletUseCase,
    RegisterUserUseCase,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.exceptions import (
    AccessDeniedError,
    BusinessRuleViolationError,
    DomainValidationError,
    DuplicateUserError,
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


def test_register_user(session: Session) -> None:
    use_case = RegisterUserUseCase(session)

    user = use_case.execute(
        email=" TEST@example.com ",
        password="secure-password",
    )

    assert user.email == "test@example.com"
    assert user.password_hash != "secure-password"
    assert verify_password("secure-password", user.password_hash)
    assert not verify_password("wrong-password", user.password_hash)


def test_register_user_rejects_duplicate_email(
    session: Session,
) -> None:
    use_case = RegisterUserUseCase(session)

    use_case.execute("user@example.com", "secure-password")

    with pytest.raises(DuplicateUserError):
        use_case.execute("USER@example.com", "another-password")


def test_register_user_rejects_invalid_data(
    session: Session,
) -> None:
    use_case = RegisterUserUseCase(session)

    with pytest.raises(DomainValidationError):
        use_case.execute("invalid-email", "secure-password")

    with pytest.raises(DomainValidationError):
        use_case.execute("user@example.com", "short")


def test_create_wallet(session: Session) -> None:
    user = RegisterUserUseCase(session).execute(
        "owner@example.com",
        "secure-password",
    )

    wallet = CreateWalletUseCase(session).execute(
        owner_id=user.id,
        name="Основний гаманець",
        currency="UAH",
    )

    assert wallet.owner_id == user.id
    assert wallet.name == "Основний гаманець"
    assert wallet.currency == "UAH"


def test_create_wallet_rejects_missing_owner(
    session: Session,
) -> None:
    use_case = CreateWalletUseCase(session)

    with pytest.raises(EntityNotFoundError):
        use_case.execute(
            owner_id=uuid4(),
            name="Основний гаманець",
        )


def test_owner_can_create_category(session: Session) -> None:
    user = RegisterUserUseCase(session).execute(
        "owner@example.com",
        "secure-password",
    )
    wallet = CreateWalletUseCase(session).execute(
        owner_id=user.id,
        name="Основний гаманець",
    )

    category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Продукти",
        transaction_type=TransactionType.EXPENSE,
    )

    assert category.wallet_id == wallet.id
    assert category.name == "Продукти"
    assert category.type == TransactionType.EXPENSE


def test_editor_can_create_category(session: Session) -> None:
    register = RegisterUserUseCase(session)
    owner = register.execute("owner@example.com", "secure-password")
    editor = register.execute("editor@example.com", "secure-password")

    wallet = CreateWalletUseCase(session).execute(
        owner_id=owner.id,
        name="Спільний гаманець",
    )

    session.add(
        WalletMemberRecord(
            wallet_id=wallet.id,
            user_id=editor.id,
            role="editor",
        )
    )
    session.commit()

    category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=editor.id,
        name="Транспорт",
        transaction_type=TransactionType.EXPENSE,
    )

    assert category.name == "Транспорт"


def test_viewer_cannot_create_category(session: Session) -> None:
    register = RegisterUserUseCase(session)
    owner = register.execute("owner@example.com", "secure-password")
    viewer = register.execute("viewer@example.com", "secure-password")

    wallet = CreateWalletUseCase(session).execute(
        owner_id=owner.id,
        name="Спільний гаманець",
    )

    session.add(
        WalletMemberRecord(
            wallet_id=wallet.id,
            user_id=viewer.id,
            role="viewer",
        )
    )
    session.commit()

    with pytest.raises(AccessDeniedError):
        CreateCategoryUseCase(session).execute(
            wallet_id=wallet.id,
            user_id=viewer.id,
            name="Розваги",
            transaction_type=TransactionType.EXPENSE,
        )


def test_category_name_must_be_unique_in_wallet(
    session: Session,
) -> None:
    user = RegisterUserUseCase(session).execute(
        "owner@example.com",
        "secure-password",
    )
    wallet = CreateWalletUseCase(session).execute(
        owner_id=user.id,
        name="Основний гаманець",
    )
    use_case = CreateCategoryUseCase(session)

    use_case.execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Продукти",
        transaction_type=TransactionType.EXPENSE,
    )

    with pytest.raises(BusinessRuleViolationError):
        use_case.execute(
            wallet_id=wallet.id,
            user_id=user.id,
            name=" ПРОДУКТИ ",
            transaction_type=TransactionType.EXPENSE,
        )


def test_create_category_rejects_missing_wallet(
    session: Session,
) -> None:
    user = RegisterUserUseCase(session).execute(
        "owner@example.com",
        "secure-password",
    )

    with pytest.raises(EntityNotFoundError):
        CreateCategoryUseCase(session).execute(
            wallet_id=uuid4(),
            user_id=user.id,
            name="Продукти",
            transaction_type=TransactionType.EXPENSE,
        )
