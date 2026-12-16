from decimal import Decimal

from personal_expense_tracker.adapters.importers.factory import (
    parse_statement,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    TransactionType,
)


def test_factory_selects_csv_parser() -> None:
    content = (
        b"date,amount,description\n"
        b"2026-12-01,-100,Groceries\n"
    )

    records = list(
        parse_statement(
            content,
            ImportFileFormat.CSV,
            default_currency="UAH",
        )
    )

    assert len(records) == 1
    assert records[0].transaction is not None
    assert records[0].transaction.amount == Decimal("100")
    assert records[0].transaction.type is TransactionType.EXPENSE