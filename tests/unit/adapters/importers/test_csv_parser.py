from datetime import date
from decimal import Decimal

import pytest

from personal_expense_tracker.adapters.importers.csv_parser import (
    parse_csv_statement,
)
from personal_expense_tracker.adapters.importers.schemas import (
    StatementFormatError,
)
from personal_expense_tracker.domain.enums import TransactionType


def test_parse_csv_statement_with_income_and_expense() -> None:
    content = (
        b"date,amount,description,type,external_id,currency\n"
        b"2026-12-01,-250.50,Groceries,expense,TXN-001,UAH\n"
        b"2026-12-02,15000.00,Salary,income,TXN-002,UAH\n"
    )

    records = list(parse_csv_statement(content))

    assert len(records) == 2
    assert records[0].error is None
    assert records[0].transaction is not None
    assert records[0].transaction.amount == Decimal("250.50")
    assert records[0].transaction.type is TransactionType.EXPENSE
    assert records[0].transaction.transaction_date == date(2026, 12, 1)
    assert records[0].transaction.external_id == "TXN-001"

    assert records[1].error is None
    assert records[1].transaction is not None
    assert records[1].transaction.amount == Decimal("15000.00")
    assert records[1].transaction.type is TransactionType.INCOME


def test_parse_csv_statement_with_semicolon_and_decimal_comma() -> None:
    content = (
        b"date;amount;description;type\n"
        b"01.12.2026;-250,50;Groceries;expense\n"
    )

    records = list(parse_csv_statement(content))

    assert len(records) == 1
    assert records[0].transaction is not None
    assert records[0].transaction.amount == Decimal("250.50")
    assert records[0].transaction.currency == "UAH"


def test_parse_csv_statement_keeps_processing_after_invalid_row() -> None:
    content = (
        b"date,amount,description\n"
        b"2026-12-01,-100,Groceries\n"
        b"invalid-date,200,Salary\n"
        b"2026-12-03,300,Refund\n"
    )

    records = list(parse_csv_statement(content))

    assert len(records) == 3
    assert records[0].transaction is not None
    assert records[0].error is None

    assert records[1].transaction is None
    assert records[1].error is not None

    assert records[2].transaction is not None
    assert records[2].error is None


def test_parse_csv_statement_rejects_missing_required_columns() -> None:
    content = b"description,type\nGroceries,expense\n"

    with pytest.raises(StatementFormatError):
        list(parse_csv_statement(content))


def test_parse_csv_statement_rejects_incompatible_type_and_amount() -> None:
    content = (
        b"date,amount,type\n"
        b"2026-12-01,-100,income\n"
    )

    records = list(parse_csv_statement(content))

    assert len(records) == 1
    assert records[0].transaction is None
    assert records[0].error is not None


def test_parse_csv_statement_rejects_invalid_currency() -> None:
    content = (
        b"date,amount,currency\n"
        b"2026-12-01,-100,INVALID\n"
    )

    records = list(parse_csv_statement(content))

    assert len(records) == 1
    assert records[0].transaction is None
    assert records[0].error is not None


def test_parse_csv_statement_rejects_invalid_encoding() -> None:
    with pytest.raises(StatementFormatError):
        list(parse_csv_statement(b"\xff\xfe\xfa"))