
from enum import StrEnum


class TransactionType(StrEnum):
    """Визначає тип фінансової операції."""

    INCOME = "income"
    EXPENSE = "expense"


class WalletRole(StrEnum):
    """Визначає рівень доступу користувача до гаманця."""

    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


class ImportFileFormat(StrEnum):
    """Визначає підтримувані формати банківських виписок."""

    CSV = "csv"
    OFX = "ofx"


class ImportStatus(StrEnum):
    """Визначає поточний стан імпорту банківської виписки."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"
