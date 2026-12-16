
from uuid import uuid4

import pytest

from personal_expense_tracker.domain.enums import ImportFileFormat, ImportStatus
from personal_expense_tracker.domain.exceptions import BusinessRuleViolationError
from personal_expense_tracker.domain.models import ImportBatch
from personal_expense_tracker.services.import_service import (
    record_import_result,
    transition_import_status,
)


def make_batch(total_records: int = 10) -> ImportBatch:
    return ImportBatch(
        wallet_id=uuid4(),
        uploaded_by_user_id=uuid4(),
        file_name="statement.csv",
        file_format=ImportFileFormat.CSV,
        file_hash="a" * 64,
        total_records=total_records,
    )


def test_transitions_from_pending_to_processing() -> None:
    batch = make_batch()

    transition_import_status(batch, ImportStatus.PROCESSING)

    assert batch.status == ImportStatus.PROCESSING


def test_rejects_invalid_status_transition() -> None:
    batch = make_batch()

    with pytest.raises(BusinessRuleViolationError):
        transition_import_status(batch, ImportStatus.COMPLETED)


@pytest.mark.parametrize(
    "final_status",
    [
        ImportStatus.COMPLETED,
        ImportStatus.COMPLETED_WITH_ERRORS,
        ImportStatus.FAILED,
    ],
)
def test_processing_can_reach_final_status(
    final_status: ImportStatus,
) -> None:
    batch = make_batch()
    transition_import_status(batch, ImportStatus.PROCESSING)

    transition_import_status(batch, final_status)

    assert batch.status == final_status


def test_terminal_status_cannot_be_changed() -> None:
    batch = make_batch()
    transition_import_status(batch, ImportStatus.PROCESSING)
    transition_import_status(batch, ImportStatus.COMPLETED)

    with pytest.raises(BusinessRuleViolationError):
        transition_import_status(batch, ImportStatus.PROCESSING)


def test_records_import_results() -> None:
    batch = make_batch()
    transition_import_status(batch, ImportStatus.PROCESSING)

    record_import_result(
        batch,
        imported=6,
        skipped=2,
        failed=1,
    )

    assert batch.imported_records == 6
    assert batch.skipped_records == 2
    assert batch.failed_records == 1


def test_rejects_negative_import_result() -> None:
    batch = make_batch()
    transition_import_status(batch, ImportStatus.PROCESSING)

    with pytest.raises(BusinessRuleViolationError):
        record_import_result(batch, imported=-1)


def test_rejects_more_records_than_total() -> None:
    batch = make_batch(total_records=5)
    transition_import_status(batch, ImportStatus.PROCESSING)

    with pytest.raises(BusinessRuleViolationError):
        record_import_result(batch, imported=6)


def test_cannot_record_results_before_processing() -> None:
    batch = make_batch()

    with pytest.raises(BusinessRuleViolationError):
        record_import_result(batch, imported=1)
