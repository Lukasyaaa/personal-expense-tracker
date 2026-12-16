from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from typing import Any

from ofxtools.Parser import OFXTree

from personal_expense_tracker.domain.enums import TransactionType

from .schemas import (
    ImportRecord,
    ParsedBankTransaction,
    StatementFormatError,
)


def _parse_ofx_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    raise ValueError("OFX-запис містить некоректну дату.")


def _parse_ofx_amount(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (ValueError, TypeError, ArithmeticError) as error:
        raise ValueError("OFX-запис містить некоректну суму.") from error

    if not amount.is_finite() or amount == 0:
        raise ValueError("Сума OFX-запису має бути скінченною та ненульовою.")

    return amount


def _parse_ofx_currency(value: Any, default_currency: str) -> str:
    currency = str(value or default_currency).strip().upper()

    if len(currency) != 3 or not currency.isalpha():
        raise ValueError(f"Некоректний код валюти: {currency!r}.")

    return currency


def parse_ofx_statement(
    content: bytes,
    default_currency: str = "UAH",
) -> Iterator[ImportRecord]:
    """Перетворює OFX-виписку на послідовність нормалізованих записів."""

    if not content.strip():
        raise StatementFormatError("OFX-файл порожній.")

    try:
        parser = OFXTree()
        parser.parse(BytesIO(content))
        ofx = parser.convert()
        statements = ofx.statements
    except Exception as error:
        raise StatementFormatError(
            "Не вдалося розібрати OFX-файл. Перевірте його структуру."
        ) from error

    if not statements:
        raise StatementFormatError(
            "OFX-файл не містить банківських виписок."
        )

    record_number = 0

    for statement in statements:
        statement_currency = (
            getattr(statement, "curdef", None)
            or getattr(statement, "currency", None)
            or default_currency
        )

        try:
            transactions = statement.transactions
        except (AttributeError, TypeError) as error:
            raise StatementFormatError(
                "OFX-виписка не містить списку транзакцій."
            ) from error

        for source_transaction in transactions:
            record_number += 1

            try:
                signed_amount = _parse_ofx_amount(
                    source_transaction.trnamt
                )
                transaction_date = _parse_ofx_date(
                    source_transaction.dtposted
                )
                currency = _parse_ofx_currency(
                    statement_currency,
                    default_currency,
                )

                name = str(
                    getattr(source_transaction, "name", "") or ""
                ).strip()
                memo = str(
                    getattr(source_transaction, "memo", "") or ""
                ).strip()
                description = " ".join(
                    part for part in (name, memo) if part
                )

                transaction = ParsedBankTransaction(
                    amount=abs(signed_amount),
                    type=(
                        TransactionType.INCOME
                        if signed_amount > 0
                        else TransactionType.EXPENSE
                    ),
                    transaction_date=transaction_date,
                    description=description,
                    currency=currency,
                    external_id=(
                        str(source_transaction.fitid).strip()
                        if getattr(source_transaction, "fitid", None)
                        else None
                    ),
                )

                yield ImportRecord(
                    record_number=record_number,
                    transaction=transaction,
                )

            except (ValueError, TypeError, AttributeError) as error:
                yield ImportRecord(
                    record_number=record_number,
                    error=str(error),
                )