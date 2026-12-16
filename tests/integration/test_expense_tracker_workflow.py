
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import TransactionRecord
from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    ImportBatchRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.application.use_cases import (
    CreateBudgetUseCase,
    CreateCategoryUseCase,
    CreateWalletUseCase,
    GetBudgetSummaryUseCase,
    RegisterUserUseCase,
)
from personal_expense_tracker.application.use_cases.import_bank_statement import (
    ImportBankStatementUseCase,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
    TransactionType,
)
from personal_expense_tracker.domain.exceptions import DuplicateImportError


def test_complete_expense_tracker_workflow(db_session: Session) -> None:
    """Перевіряє повний сценарій роботи трекера особистих витрат."""
    session = db_session

    # 1. Реєстрація користувача.
    user = RegisterUserUseCase(session).execute(
        "workflow-test@example.com",
        "secure-password",
    )

    # 2. Створення гаманця.
    wallet = CreateWalletUseCase(session).execute(
        owner_id=user.id,
        name="Інтеграційний гаманець",
        currency="UAH",
    )

    # 3. Створення категорій доходів і витрат.
    income_category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Заробітна плата",
        transaction_type=TransactionType.INCOME,
    )

    expense_category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Продукти",
        transaction_type=TransactionType.EXPENSE,
    )

    # 4. Створення бюджету.
    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=expense_category.id,
        limit_amount=Decimal("1000.00"),
        period_start=date(2026, 12, 1),
        period_end=date(2026, 12, 31),
    )

    # 5. Підготовка CSV-виписки.
    content = (
        b"date,amount,description,type,external_id,currency\n"
        b"2026-12-16,2500.00,Salary,income,WORKFLOW-001,UAH\n"
        b"2026-12-16,-350.50,Groceries,expense,WORKFLOW-002,UAH\n"
        b"2026-12-16,-120.00,Shopping,expense,WORKFLOW-003,UAH\n"
    )

    # 6. Імпорт виписки через реальні репозиторії.
    import_use_case = ImportBankStatementUseCase(
        session=session,
        wallet_repository=WalletRepository(session),
        wallet_member_repository=WalletMemberRepository(session),
        category_repository=CategoryRepository(session),
        transaction_repository=TransactionRepository(session),
        import_batch_repository=ImportBatchRepository(session),
    )

    import_arguments = {
        "wallet_id": wallet.id,
        "user_id": user.id,
        "income_category_id": income_category.id,
        "expense_category_id": expense_category.id,
        "file_name": "workflow-statement.csv",
        "file_format": ImportFileFormat.CSV,
        "content": content,
    }

    batch = import_use_case.execute(**import_arguments)

    assert batch.status is ImportStatus.COMPLETED
    assert batch.total_records == 3
    assert batch.imported_records == 3
    assert batch.skipped_records == 0
    assert batch.failed_records == 0

    # 7. Перевірка фактично збережених транзакцій.
    transactions = TransactionRepository(session).list_by_wallet(
        wallet.id
    )

    assert len(transactions) == 3

    income = sum(
        (
            transaction.amount
            for transaction in transactions
            if transaction.type is TransactionType.INCOME
        ),
        Decimal("0"),
    )

    expenses = sum(
        (
            transaction.amount
            for transaction in transactions
            if transaction.type is TransactionType.EXPENSE
        ),
        Decimal("0"),
    )

    assert income == Decimal("2500.00")
    assert expenses == Decimal("470.50")
    assert income - expenses == Decimal("2029.50")

    # 8. Перевірка використання бюджету.
    summary = GetBudgetSummaryUseCase(session).execute(
        budget_id=budget.id,
        user_id=user.id,
    )

    assert summary.spent_amount == Decimal("470.50")
    assert summary.remaining_amount == Decimal("529.50")
    assert summary.is_exceeded is False

    # 9. Повторний імпорт тієї самої виписки має бути відхилений.
    with pytest.raises(DuplicateImportError):
        import_use_case.execute(**import_arguments)

    # 10. Перевірка відсутності повторно створених транзакцій.
    transaction_count = session.scalar(
        select(func.count()).select_from(TransactionRecord)
    )

    assert transaction_count == 3
