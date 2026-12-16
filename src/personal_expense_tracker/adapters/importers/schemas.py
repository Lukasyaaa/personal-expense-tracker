from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from personal_expense_tracker.domain.enums import TransactionType


class StatementFormatError(ValueError):
    """Помилка структури або формату банківської виписки."""


@dataclass(frozen=True)
class ParsedBankTransaction:
    """Нормалізований банківський запис до створення доменної транзакції."""

    amount: Decimal
    type: TransactionType
    transaction_date: date
    description: str
    currency: str
    external_id: str | None = None


@dataclass(frozen=True)
class ImportRecord:
    """Результат обробки одного запису банківської виписки."""

    record_number: int
    transaction: ParsedBankTransaction | None = None
    error: str | None = None

    def __post_init__(self) -> None:
        if self.record_number < 1:
            raise ValueError("Номер запису має бути додатним.")

        if (self.transaction is None) == (self.error is None):
            raise ValueError(
                "Запис повинен містити або транзакцію, або опис помилки."
            )