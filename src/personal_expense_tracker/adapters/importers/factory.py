from collections.abc import Iterator

from personal_expense_tracker.domain.enums import ImportFileFormat

from .csv_parser import parse_csv_statement
from .ofx_parser import parse_ofx_statement
from .schemas import ImportRecord, StatementFormatError


def parse_statement(
    content: bytes,
    file_format: ImportFileFormat,
    default_currency: str = "UAH",
) -> Iterator[ImportRecord]:
    """Вибирає парсер відповідно до формату банківської виписки."""

    if file_format is ImportFileFormat.CSV:
        return parse_csv_statement(content, default_currency)

    if file_format is ImportFileFormat.OFX:
        return parse_ofx_statement(content, default_currency)

    raise StatementFormatError(
        f"Непідтримуваний формат виписки: {file_format!r}."
    )