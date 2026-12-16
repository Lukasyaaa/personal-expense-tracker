import csv
import io
from collections.abc import Iterator, Sequence
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from personal_expense_tracker.domain.enums import TransactionType

from .schemas import (
    ImportRecord,
    ParsedBankTransaction,
    StatementFormatError,
)

_COLUMN_ALIASES = {
    "date": {"date", "transaction_date", "posted_date", "dtposted"},
    "amount": {"amount", "sum", "value", "trnamt"},
    "description": {"description", "memo", "name", "details", "purpose"},
    "type": {"type", "transaction_type", "direction"},
    "external_id": {"external_id", "id", "fitid", "transaction_id"},
    "currency": {"currency", "cur", "currency_code"},
}

_INCOME_TYPES = {"income", "credit", "deposit", "прибуток", "дохід"}
_EXPENSE_TYPES = {"expense", "debit", "withdrawal", "витрата", "видаток"}


def _normalize_header(value: str) -> str:
    return value.strip().lower().replace(" ", "_").replace("-", "_")


def _resolve_columns(
    headers: Sequence[str | None],
) -> dict[str, str]:
    normalized_headers = {
        _normalize_header(header): header
        for header in headers
        if header is not None
    }

    resolved: dict[str, str] = {}

    for canonical_name, aliases in _COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized_headers:
                resolved[canonical_name] = normalized_headers[alias]
                break

    missing = {"date", "amount"} - resolved.keys()
    if missing:
        missing_names = ", ".join(sorted(missing))
        raise StatementFormatError(
            f"У CSV відсутні обов'язкові стовпці: {missing_names}."
        )

    return resolved


def _parse_date(value: str) -> date:
    normalized = value.strip()

    formats = (
        "%Y-%m-%d",
        "%d.%m.%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
    )

    for date_format in formats:
        try:
            return datetime.strptime(normalized, date_format).date()
        except ValueError:
            continue

    raise ValueError(f"Невідомий формат дати: {normalized!r}.")


def _parse_amount(value: str) -> Decimal:
    normalized = (
        value.strip()
        .replace("\u00a0", "")
        .replace(" ", "")
        .replace("'", "")
    )

    if not normalized:
        raise ValueError("Сума не може бути порожньою.")

    if "," in normalized and "." not in normalized:
        normalized = normalized.replace(",", ".")
    elif "," in normalized and "." in normalized:
        if normalized.rfind(",") > normalized.rfind("."):
            normalized = normalized.replace(".", "").replace(",", ".")
        else:
            normalized = normalized.replace(",", "")

    try:
        amount = Decimal(normalized)
    except InvalidOperation as error:
        raise ValueError(f"Некоректна сума: {value!r}.") from error

    if not amount.is_finite() or amount == 0:
        raise ValueError("Сума має бути скінченною та відмінною від нуля.")

    return amount


def _parse_transaction_type(
    value: str,
    signed_amount: Decimal,
) -> TransactionType:
    normalized = value.strip().lower()

    if not normalized:
        return (
            TransactionType.INCOME
            if signed_amount > 0
            else TransactionType.EXPENSE
        )

    if normalized in _INCOME_TYPES:
        transaction_type = TransactionType.INCOME
    elif normalized in _EXPENSE_TYPES:
        transaction_type = TransactionType.EXPENSE
    else:
        raise ValueError(f"Невідомий тип транзакції: {value!r}.")

    if transaction_type is TransactionType.INCOME and signed_amount < 0:
        raise ValueError(
            "Тип income не відповідає від'ємному значенню суми."
        )

    if transaction_type is TransactionType.EXPENSE and signed_amount > 0:
        raise ValueError(
            "Тип expense не відповідає додатному значенню суми."
        )

    return transaction_type


def _parse_currency(value: str, default_currency: str) -> str:
    currency = value.strip().upper() or default_currency.upper()

    if len(currency) != 3 or not currency.isalpha():
        raise ValueError(f"Некоректний код валюти: {currency!r}.")

    return currency


def _get_cell(
    row: dict[str | None, str | None],
    columns: dict[str, str],
    column_name: str,
) -> str:
    column = columns.get(column_name)
    if column is None:
        return ""

    return (row.get(column) or "").strip()


def parse_csv_statement(
    content: bytes,
    default_currency: str = "UAH",
) -> Iterator[ImportRecord]:
    """Перетворює CSV-виписку на послідовність нормалізованих записів."""

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise StatementFormatError(
            "CSV-файл повинен бути закодований у UTF-8."
        ) from error

    if not text.strip():
        raise StatementFormatError("CSV-файл порожній.")

    sample = text[:8192]

    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)

    if not reader.fieldnames:
        raise StatementFormatError("CSV-файл не містить заголовків.")

    columns = _resolve_columns(reader.fieldnames)

    for record_number, row in enumerate(reader, start=1):
        if not any((value or "").strip() for value in row.values()):
            continue

        try:
            signed_amount = _parse_amount(
                _get_cell(row, columns, "amount")
            )
            transaction_date = _parse_date(
                _get_cell(row, columns, "date")
            )
            transaction_type = _parse_transaction_type(
                _get_cell(row, columns, "type"),
                signed_amount,
            )
            currency = _parse_currency(
                _get_cell(row, columns, "currency"),
                default_currency,
            )

            transaction = ParsedBankTransaction(
                amount=abs(signed_amount),
                type=transaction_type,
                transaction_date=transaction_date,
                description=_get_cell(row, columns, "description"),
                currency=currency,
                external_id=(
                    _get_cell(row, columns, "external_id") or None
                ),
            )

            yield ImportRecord(
                record_number=record_number,
                transaction=transaction,
            )

        except (ValueError, InvalidOperation) as error:
            yield ImportRecord(
                record_number=record_number,
                error=str(error),
            )