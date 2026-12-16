
import json
import logging
from datetime import datetime, timedelta

from personal_expense_tracker.logging_config import JsonFormatter


def test_json_formatter_creates_valid_json() -> None:
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Перевірка журналювання",
        args=(),
        exc_info=None,
    )

    formatter = JsonFormatter()
    result = formatter.format(record)

    data = json.loads(result)

    assert data["level"] == "INFO"
    assert data["logger"] == "test_logger"
    assert data["message"] == "Перевірка журналювання"


def test_json_formatter_includes_utc_timestamp() -> None:
    record = logging.LogRecord(
        name="test_logger",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="Попередження",
        args=(),
        exc_info=None,
    )

    formatter = JsonFormatter()
    result = formatter.format(record)

    data = json.loads(result)
    timestamp = datetime.fromisoformat(data["timestamp"])

    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset() == timedelta(0)
