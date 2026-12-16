
from datetime import UTC, datetime, time

from personal_expense_tracker.adapters.database.models import (
    BudgetRecord,
    CategoryRecord,
    ImportBatchRecord,
    TransactionRecord,
    UserRecord,
    WalletRecord,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
    TransactionType,
)
from personal_expense_tracker.domain.models import (
    Budget,
    Category,
    ImportBatch,
    Transaction,
    User,
    Wallet,
)


def _normalize_datetime(value: datetime) -> datetime:
    """Нормалізує дату й час до UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def user_to_domain(record: UserRecord) -> User:
    """Перетворює ORM-запис користувача на доменну сутність."""
    return User(
        id=record.id,
        email=record.email,
        password_hash=record.password_hash,
        created_at=_normalize_datetime(record.created_at),
    )


def wallet_to_domain(record: WalletRecord) -> Wallet:
    """Перетворює ORM-запис гаманця на доменну сутність."""
    return Wallet(
        id=record.id,
        owner_id=record.owner_id,
        name=record.name,
        currency=record.currency,
        created_at=_normalize_datetime(record.created_at),
    )


def category_to_domain(record: CategoryRecord) -> Category:
    """Перетворює ORM-запис категорії на доменну сутність."""
    return Category(
        id=record.id,
        wallet_id=record.wallet_id,
        name=record.name,
        type=TransactionType(record.transaction_type),
        created_at=_normalize_datetime(record.created_at),
    )


def user_to_record(user: User) -> UserRecord:
    """Перетворює доменну сутність користувача на ORM-запис."""
    return UserRecord(
        id=user.id,
        email=user.email,
        password_hash=user.password_hash,
        created_at=user.created_at,
    )


def wallet_to_record(wallet: Wallet) -> WalletRecord:
    """Перетворює доменну сутність гаманця на ORM-запис."""
    return WalletRecord(
        id=wallet.id,
        owner_id=wallet.owner_id,
        name=wallet.name,
        currency=wallet.currency,
        created_at=wallet.created_at,
    )


def category_to_record(category: Category) -> CategoryRecord:
    """Перетворює доменну сутність категорії на ORM-запис."""
    return CategoryRecord(
        id=category.id,
        wallet_id=category.wallet_id,
        name=category.name,
        transaction_type=category.type.value,
    )

def transaction_to_domain(record: TransactionRecord) -> Transaction:
    """Перетворює ORM-запис транзакції на доменну сутність."""
    occurred_at = _normalize_datetime(record.occurred_at)

    return Transaction(
        id=record.id,
        wallet_id=record.wallet_id,
        category_id=record.category_id,
        amount=record.amount,
        type=TransactionType(record.transaction_type),
        transaction_date=occurred_at.date(),
        currency=record.currency,
        description=record.description,
        external_id=record.external_id,
        deduplication_key=record.deduplication_key,
        import_batch_id=record.import_batch_id,
        created_at=_normalize_datetime(record.created_at),
    )


def transaction_to_record(transaction: Transaction) -> TransactionRecord:
    """Перетворює доменну транзакцію на ORM-запис."""
    occurred_at = datetime.combine(
        transaction.transaction_date,
        time.min,
        tzinfo=UTC,
    )

    return TransactionRecord(
        id=transaction.id,
        wallet_id=transaction.wallet_id,
        category_id=transaction.category_id,
        transaction_type=transaction.type.value,
        amount=transaction.amount,
        currency=transaction.currency,
        description=transaction.description,
        occurred_at=occurred_at,
        external_id=transaction.external_id,
        deduplication_key=transaction.deduplication_key,
        import_batch_id=transaction.import_batch_id,
        created_at=transaction.created_at,
    )


def budget_to_domain(record: BudgetRecord) -> Budget:
    """Перетворює ORM-запис бюджету на доменну сутність."""
    return Budget(
        id=record.id,
        wallet_id=record.wallet_id,
        category_id=record.category_id,
        limit_amount=record.limit_amount,
        period_start=record.period_start,
        period_end=record.period_end,
        created_at=_normalize_datetime(record.created_at),
    )


def budget_to_record(budget: Budget) -> BudgetRecord:
    """Перетворює доменний бюджет на ORM-запис."""
    return BudgetRecord(
        id=budget.id,
        wallet_id=budget.wallet_id,
        category_id=budget.category_id,
        limit_amount=budget.limit_amount,
        period_start=budget.period_start,
        period_end=budget.period_end,
        created_at=budget.created_at,
    )

def import_batch_to_domain(record: ImportBatchRecord) -> ImportBatch:
    """Перетворює ORM-запис імпорту на доменну сутність."""
    return ImportBatch(
        id=record.id,
        wallet_id=record.wallet_id,
        uploaded_by_user_id=record.uploaded_by_user_id,
        file_name=record.file_name,
        file_format=ImportFileFormat(record.file_format),
        file_hash=record.file_hash,
        status=ImportStatus(record.status),
        total_records=record.total_records,
        imported_records=record.imported_records,
        skipped_records=record.skipped_records,
        failed_records=record.failed_records,
        created_at=_normalize_datetime(record.created_at),
    )


def import_batch_to_record(batch: ImportBatch) -> ImportBatchRecord:
    """Перетворює доменну сутність імпорту на ORM-запис."""
    return ImportBatchRecord(
        id=batch.id,
        wallet_id=batch.wallet_id,
        uploaded_by_user_id=batch.uploaded_by_user_id,
        file_name=batch.file_name,
        file_format=batch.file_format.value,
        status=batch.status.value,
        file_hash=batch.file_hash,
        total_records=batch.total_records,
        imported_records=batch.imported_records,
        skipped_records=batch.skipped_records,
        failed_records=batch.failed_records,
        created_at=batch.created_at,
    )