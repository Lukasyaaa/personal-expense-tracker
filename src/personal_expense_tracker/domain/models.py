
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
    TransactionType,
    WalletRole,
)
from personal_expense_tracker.domain.exceptions import DomainValidationError


def _validate_positive_amount(amount: Decimal, field_name: str) -> None:
    """Перевіряє, що грошове значення є скінченним і додатним."""
    if not amount.is_finite() or amount <= Decimal("0"):
        raise DomainValidationError(
            f"{field_name} має бути скінченним додатним числом."
        )


def _validate_non_empty(value: str, field_name: str) -> None:
    """Перевіряє, що текстове значення не є порожнім."""
    if not value.strip():
        raise DomainValidationError(
            f"{field_name} не може бути порожнім."
        )


def _validate_aware_datetime(value: datetime, field_name: str) -> None:
    """Перевіряє наявність часового поясу в даті й часі."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise DomainValidationError(
            f"{field_name} має містити інформацію про часовий пояс."
        )


@dataclass
class User:
    """Представляє користувача системи."""

    email: str
    password_hash: str
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.email = self.email.strip().lower()
        _validate_non_empty(self.email, "Email")
        _validate_non_empty(self.password_hash, "Хеш пароля")
        _validate_aware_datetime(self.created_at, "Дата створення користувача")


@dataclass
class Wallet:
    """Представляє фінансовий кошелек користувача."""

    owner_id: UUID
    name: str
    currency: str = "UAH"
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        self.currency = self.currency.strip().upper()

        _validate_non_empty(self.name, "Назва гаманця")

        if len(self.currency) != 3 or not self.currency.isalpha():
            raise DomainValidationError(
                "Валюта має бути трилітерним кодом."
            )

        _validate_aware_datetime(self.created_at, "Дата створення гаманця")


@dataclass
class WalletMember:
    """Представляє учасника спільного фінансового гаманця."""

    wallet_id: UUID
    user_id: UUID
    role: WalletRole
    id: UUID = field(default_factory=uuid4)
    joined_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if self.role == WalletRole.OWNER:
            raise DomainValidationError(
                "Власник гаманця визначається через поле owner_id."
            )

        _validate_aware_datetime(self.joined_at, "Дата приєднання")


@dataclass
class Category:
    """Представляє категорію доходів або витрат."""

    wallet_id: UUID
    name: str
    type: TransactionType
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        _validate_non_empty(self.name, "Назва категорії")
        _validate_aware_datetime(self.created_at, "Дата створення категорії")


@dataclass
class Transaction:
    """Представляє фінансову операцію."""

    wallet_id: UUID
    category_id: UUID
    amount: Decimal
    type: TransactionType
    transaction_date: date
    currency: str = "UAH"
    description: str = ""
    external_id: str | None = None
    deduplication_key: str | None = None
    import_batch_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        _validate_positive_amount(self.amount, "Сума операції")
        _validate_aware_datetime(self.created_at, "Дата створення операції")

        self.description = self.description.strip()

        if self.external_id is not None:
            self.external_id = self.external_id.strip()

        if self.deduplication_key is not None:
            self.deduplication_key = self.deduplication_key.strip()

        self.currency = self.currency.strip().upper()

        if len(self.currency) != 3 or not self.currency.isalpha():
            raise DomainValidationError(
                "Валюта транзакції має бути трилітерним кодом."
            )


@dataclass
class Budget:
    """Представляє бюджет для певної категорії витрат."""

    wallet_id: UUID
    category_id: UUID
    limit_amount: Decimal
    period_start: date
    period_end: date
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        _validate_positive_amount(self.limit_amount, "Ліміт бюджету")

        if self.period_start > self.period_end:
            raise DomainValidationError(
                "Початок бюджетного періоду не може бути пізніше його завершення."
            )

        _validate_aware_datetime(self.created_at, "Дата створення бюджету")


@dataclass
class Tag:
    """Представляє мітку для класифікації фінансових операцій."""

    wallet_id: UUID
    name: str
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        _validate_non_empty(self.name, "Назва мітки")
        _validate_aware_datetime(self.created_at, "Дата створення мітки")


@dataclass
class TransactionTag:
    """Представляє зв'язок між фінансовою операцією та міткою."""

    transaction_id: UUID
    tag_id: UUID


@dataclass
class ImportBatch:
    """Представляє пакет імпорту банківської виписки."""

    wallet_id: UUID
    uploaded_by_user_id: UUID
    file_name: str
    file_format: ImportFileFormat
    file_hash: str
    id: UUID = field(default_factory=uuid4)
    status: ImportStatus = ImportStatus.PENDING
    total_records: int = 0
    imported_records: int = 0
    skipped_records: int = 0
    failed_records: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.file_name = self.file_name.strip()
        self.file_hash = self.file_hash.strip().lower()

        _validate_non_empty(self.file_name, "Назва файлу")

        if len(self.file_hash) != 64 or any(
            character not in "0123456789abcdef"
            for character in self.file_hash
        ):
            raise DomainValidationError(
                "Хеш файлу має бути коректним SHA-256."
            )

        counters = (
            self.total_records,
            self.imported_records,
            self.skipped_records,
            self.failed_records,
        )

        if any(counter < 0 for counter in counters):
            raise DomainValidationError(
                "Лічильники записів не можуть бути від'ємними."
            )

        processed_records = (
            self.imported_records
            + self.skipped_records
            + self.failed_records
        )

        if processed_records > self.total_records:
            raise DomainValidationError(
                "Кількість оброблених записів перевищує загальну кількість."
            )

        _validate_aware_datetime(self.created_at, "Дата створення імпорту")
