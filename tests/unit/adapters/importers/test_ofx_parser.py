from datetime import date
from decimal import Decimal

import pytest

from personal_expense_tracker.adapters.importers.ofx_parser import (
    parse_ofx_statement,
)
from personal_expense_tracker.adapters.importers.schemas import (
    StatementFormatError,
)
from personal_expense_tracker.domain.enums import TransactionType

OFX_SAMPLE = b"""\
OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX>
<SIGNONMSGSRSV1>
<SONRS>
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<DTSERVER>20261201120000.000[-5:EST]
<LANGUAGE>ENG
</SONRS>
</SIGNONMSGSRSV1>
<BANKMSGSRSV1>
<STMTTRNRS>
<TRNUID>1
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<STMTRS>
<CURDEF>USD
<BANKACCTFROM>
<BANKID>123456789
<ACCTID>123456
<ACCTTYPE>CHECKING
</BANKACCTFROM>
<BANKTRANLIST>
<DTSTART>20261201000000
<DTEND>20261231235959
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20261201120000.000[-5:EST]
<TRNAMT>-25.50
<FITID>TXN-001
<NAME>Groceries
<MEMO>Supermarket
</STMTTRN>
<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20261202120000.000[-5:EST]
<TRNAMT>1500.00
<FITID>TXN-002
<NAME>Salary
</STMTTRN>
</BANKTRANLIST>
<LEDGERBAL>
<BALAMT>1474.50
<DTASOF>20261202120000.000[-5:EST]
</LEDGERBAL>
</STMTRS>
</STMTTRNRS>
</BANKMSGSRSV1>
</OFX>
"""


def test_parse_ofx_statement_with_income_and_expense() -> None:
    records = list(parse_ofx_statement(OFX_SAMPLE))

    assert len(records) == 2

    expense = records[0].transaction
    assert expense is not None
    assert expense.amount == Decimal("25.50")
    assert expense.type is TransactionType.EXPENSE
    assert expense.transaction_date == date(2026, 12, 1)
    assert expense.currency == "USD"
    assert expense.external_id == "TXN-001"
    assert expense.description == "Groceries Supermarket"

    income = records[1].transaction
    assert income is not None
    assert income.amount == Decimal("1500.00")
    assert income.type is TransactionType.INCOME
    assert income.external_id == "TXN-002"


def test_parse_ofx_statement_rejects_empty_content() -> None:
    with pytest.raises(StatementFormatError):
        list(parse_ofx_statement(b""))


def test_parse_ofx_statement_rejects_invalid_document() -> None:
    with pytest.raises(StatementFormatError):
        list(parse_ofx_statement(b"This is not an OFX document"))