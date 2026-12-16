import argparse
import logging
from datetime import date
from decimal import Decimal
from getpass import getpass
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.session import SessionLocal
from personal_expense_tracker.adapters.repositories import (
    BudgetRepository,
    CategoryRepository,
    ImportBatchRepository,
    TransactionRepository,
    UserRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.application.use_cases import (
    CreateBudgetUseCase,
    CreateCategoryUseCase,
    CreateTransactionUseCase,
    CreateWalletUseCase,
    GetBudgetSummaryUseCase,
    ImportBankStatementUseCase,
    RegisterUserUseCase,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    TransactionType,
    WalletRole,
)
from personal_expense_tracker.domain.exceptions import EntityNotFoundError
from personal_expense_tracker.logging_config import configure_logging
from personal_expense_tracker.services import require_wallet_access

logger = logging.getLogger(__name__)


def _parse_uuid(value: str) -> UUID:
    """Перетворює рядок на UUID."""
    try:
        return UUID(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "Потрібно вказати коректний UUID."
        ) from error


def _create_parser() -> argparse.ArgumentParser:
    """Створює парсер аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        prog="personal-expense-tracker",
        description="Керування особистими фінансами.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    import_parser = subparsers.add_parser(
        "import",
        help="Імпорт банківської виписки CSV або OFX.",
    )
    import_parser.add_argument("file", type=Path)
    import_parser.add_argument("--wallet-id", type=_parse_uuid, required=True)
    import_parser.add_argument("--user-id", type=_parse_uuid, required=True)
    import_parser.add_argument(
        "--income-category-id",
        type=_parse_uuid,
        required=True,
    )
    import_parser.add_argument(
        "--expense-category-id",
        type=_parse_uuid,
        required=True,
    )

    seed_parser = subparsers.add_parser(
        "seed",
        help="Створення демонстраційних даних.",
    )
    seed_parser.add_argument("--email", required=True)
    seed_parser.add_argument(
        "--wallet-name",
        default="Демонстраційний гаманець",
    )
    seed_parser.add_argument("--currency", default="UAH")

    report_parser = subparsers.add_parser(
        "report",
        help="Формування фінансового звіту.",
    )
    report_parser.add_argument("--wallet-id", type=_parse_uuid, required=True)
    report_parser.add_argument("--user-id", type=_parse_uuid, required=True)

    return parser


def _run_import(args: argparse.Namespace, session: Session) -> None:
    """Імпортує банківську виписку."""
    file_path: Path = args.file

    if not file_path.is_file():
        raise FileNotFoundError(f"Файл не знайдено: {file_path}")

    try:
        file_format = ImportFileFormat(file_path.suffix.lower().lstrip("."))
    except ValueError as error:
        raise ValueError(
            "Підтримуються лише файли CSV та OFX."
        ) from error

    content = file_path.read_bytes()

    use_case = ImportBankStatementUseCase(
        session=session,
        wallet_repository=WalletRepository(session),
        wallet_member_repository=WalletMemberRepository(session),
        category_repository=CategoryRepository(session),
        transaction_repository=TransactionRepository(session),
        import_batch_repository=ImportBatchRepository(session),
    )

    batch = use_case.execute(
        wallet_id=args.wallet_id,
        user_id=args.user_id,
        income_category_id=args.income_category_id,
        expense_category_id=args.expense_category_id,
        file_name=file_path.name,
        file_format=file_format,
        content=content,
    )

    print(f"Пакет імпорту: {batch.id}")
    print(f"Статус: {batch.status.value}")
    print(f"Усього записів: {batch.total_records}")
    print(f"Імпортовано: {batch.imported_records}")
    print(f"Пропущено: {batch.skipped_records}")
    print(f"Помилок: {batch.failed_records}")


def _run_seed(args: argparse.Namespace, session: Session) -> None:
    """Створює демонстраційний набір фінансових даних."""
    email: str = args.email
    password = getpass("Введіть пароль нового користувача: ")

    if len(password) < 8:
        raise ValueError("Пароль повинен містити щонайменше 8 символів.")

    users = UserRepository(session)

    if users.get_by_email(email) is not None:
        raise ValueError(
            "Користувач із такою електронною адресою вже існує. "
            "Використайте іншу адресу."
        )

    user = RegisterUserUseCase(session).execute(email, password)

    wallet = CreateWalletUseCase(session).execute(
        owner_id=user.id,
        name=args.wallet_name,
        currency=args.currency,
    )

    income_category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Заробітна плата",
        transaction_type=TransactionType.INCOME,
    )

    food_category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Продукти",
        transaction_type=TransactionType.EXPENSE,
    )

    transport_category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        name="Транспорт",
        transaction_type=TransactionType.EXPENSE,
    )

    transaction_use_case = CreateTransactionUseCase(session)
    today = date.today()

    transaction_use_case.execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=income_category.id,
        amount=Decimal("35000.00"),
        transaction_type=TransactionType.INCOME,
        transaction_date=today,
        description="Заробітна плата",
    )

    transaction_use_case.execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=food_category.id,
        amount=Decimal("4200.00"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=today,
        description="Покупки продуктів",
    )

    transaction_use_case.execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=transport_category.id,
        amount=Decimal("1200.00"),
        transaction_type=TransactionType.EXPENSE,
        transaction_date=today,
        description="Транспортні витрати",
    )

    CreateBudgetUseCase(session).execute(
        wallet_id=wallet.id,
        user_id=user.id,
        category_id=food_category.id,
        limit_amount=Decimal("6000.00"),
        period_start=today.replace(day=1),
        period_end=today,
    )

    print("Демонстраційні дані успішно створено.")
    print(f"Користувач: {user.email}")
    print(f"ID користувача: {user.id}")
    print(f"Гаманець: {wallet.name}")
    print(f"ID гаманця: {wallet.id}")
    print(f"Категорія доходів: {income_category.id}")
    print(f"Категорія витрат: {food_category.id}")
    print(f"Категорія транспорту: {transport_category.id}")


def _run_report(args: argparse.Namespace, session: Session) -> None:
    """Формує звіт про доходи, витрати та бюджети."""
    wallets = WalletRepository(session)
    members = WalletMemberRepository(session)

    wallet = wallets.get_by_id(args.wallet_id)

    if wallet is None:
        raise EntityNotFoundError("Гаманець не знайдено.")

    require_wallet_access(
        wallet=wallet,
        user_id=args.user_id,
        members=members.list_by_wallet(wallet.id),
        required_role=WalletRole.VIEWER,
    )

    transactions = TransactionRepository(session).list_by_wallet(
        wallet.id
    )

    categories = {
        category.id: category
        for category in CategoryRepository(session).list_by_wallet(wallet.id)
    }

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

    print(f"\nФінансовий звіт: {wallet.name}")
    print(f"Валюта: {wallet.currency}")
    print(f"Дата формування: {date.today()}")
    print("-" * 45)
    print(f"Доходи: {income:.2f} {wallet.currency}")
    print(f"Витрати: {expenses:.2f} {wallet.currency}")
    print(f"Баланс: {income - expenses:.2f} {wallet.currency}")

    print("\nВикористання бюджетів:")
    budgets = BudgetRepository(session).list_by_wallet(wallet.id)

    if not budgets:
        print("Бюджети відсутні.")
        return

    summary_use_case = GetBudgetSummaryUseCase(session)

    for budget in budgets:
        summary = summary_use_case.execute(
            budget_id=budget.id,
            user_id=args.user_id,
        )

        category = categories.get(budget.category_id)
        category_name = category.name if category is not None else "Невідома"

        status = "ПЕРЕВИЩЕНО" if summary.is_exceeded else "У межах бюджету"

        print(
            f"- {category_name}: "
            f"{summary.spent_amount:.2f} / "
            f"{budget.limit_amount:.2f} {wallet.currency}; "
            f"залишок {summary.remaining_amount:.2f}; "
            f"{status}"
        )


def main(argv: list[str] | None = None) -> int:
    """Запускає командний інтерфейс застосунку."""
    configure_logging()

    parser = _create_parser()
    args = parser.parse_args(argv)

    try:
        with SessionLocal() as session:
            if args.command == "import":
                _run_import(args, session)
            elif args.command == "seed":
                _run_seed(args, session)
            elif args.command == "report":
                _run_report(args, session)

        return 0

    except Exception as error:
        logger.error("Помилка виконання команди: %s", error)
        print(f"Помилка: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())