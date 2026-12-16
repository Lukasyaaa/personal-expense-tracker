from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.base import Base
from personal_expense_tracker.adapters.database.models import (
    CategoryRecord,
    TransactionRecord,
    UserRecord,
    WalletRecord,
)
from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    ImportBatchRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.application.use_cases.import_bank_statement import (
    ImportBankStatementUseCase,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
)
from personal_expense_tracker.domain.exceptions import DuplicateImportError


@pytest.fixture
def import_context() -> Iterator[tuple[Session, object, object, object]]:
    """Створює тестову базу з користувачем, гаманцем і категоріями."""
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    session = Session(engine)

    user_id = uuid4()
    wallet_id = uuid4()
    income_category_id = uuid4()
    expense_category_id = uuid4()

    session.add_all(
        [
            UserRecord(
                id=user_id,
                email="import-test@example.com",
                password_hash="test-password-hash",
            ),
            WalletRecord(
                id=wallet_id,
                owner_id=user_id,
                name="Тестовий гаманець",
                currency="UAH",
            ),
            CategoryRecord(
                id=income_category_id,
                wallet_id=wallet_id,
                name="Зарплата",
                transaction_type="income",
            ),
            CategoryRecord(
                id=expense_category_id,
                wallet_id=wallet_id,
                name="Продукти",
                transaction_type="expense",
            ),
        ]
    )
    session.commit()

    yield session, user_id, wallet_id, (
        income_category_id,
        expense_category_id,
    )

    session.close()
    engine.dispose()


def _create_use_case(session: Session) -> ImportBankStatementUseCase:
    """Створює сценарій імпорту з реальними репозиторіями."""
    return ImportBankStatementUseCase(
        session=session,
        wallet_repository=WalletRepository(session),
        wallet_member_repository=WalletMemberRepository(session),
        category_repository=CategoryRepository(session),
        transaction_repository=TransactionRepository(session),
        import_batch_repository=ImportBatchRepository(session),
    )


def test_import_bank_statement_with_valid_invalid_and_duplicate_rows(
    import_context: tuple[Session, object, object, object],
) -> None:
    session, user_id, wallet_id, category_ids = import_context
    income_category_id, expense_category_id = category_ids

    content = (
        b"date,amount,description,type,external_id,currency\n"
        b"2026-12-01,-100,Groceries,expense,TXN-001,UAH\n"
        b"2026-12-01,-100,Repeated groceries,expense,TXN-001,UAH\n"
        b"invalid-date,200,Salary,income,TXN-002,UAH\n"
    )

    use_case = _create_use_case(session)

    batch = use_case.execute(
        wallet_id=wallet_id,
        user_id=user_id,
        income_category_id=income_category_id,
        expense_category_id=expense_category_id,
        file_name="statement.csv",
        file_format=ImportFileFormat.CSV,
        content=content,
    )

    assert batch.status is ImportStatus.COMPLETED_WITH_ERRORS
    assert batch.total_records == 3
    assert batch.imported_records == 1
    assert batch.skipped_records == 1
    assert batch.failed_records == 1

    transaction_count = session.scalar(
        select(func.count()).select_from(TransactionRecord)
    )

    assert transaction_count == 1


def test_import_bank_statement_rejects_repeated_file(
    import_context: tuple[Session, object, object, object],
) -> None:
    session, user_id, wallet_id, category_ids = import_context
    income_category_id, expense_category_id = category_ids

    content = (
        b"date,amount,description,type,external_id,currency\n"
        b"2026-12-01,-100,Groceries,expense,TXN-001,UAH\n"
    )

    use_case = _create_use_case(session)

    arguments = {
        "wallet_id": wallet_id,
        "user_id": user_id,
        "income_category_id": income_category_id,
        "expense_category_id": expense_category_id,
        "file_name": "statement.csv",
        "file_format": ImportFileFormat.CSV,
        "content": content,
    }

    use_case.execute(**arguments)

    with pytest.raises(DuplicateImportError):
        use_case.execute(**arguments)