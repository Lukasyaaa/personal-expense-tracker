
from datetime import UTC, datetime

from personal_expense_tracker.adapters.database.models import (
    CategoryRecord,
    UserRecord,
    WalletRecord,
)
from personal_expense_tracker.domain.enums import TransactionType
from personal_expense_tracker.domain.models import Category, User, Wallet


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
