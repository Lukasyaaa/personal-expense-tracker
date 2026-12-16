
from personal_expense_tracker.domain.enums import ImportStatus
from personal_expense_tracker.domain.exceptions import BusinessRuleViolationError
from personal_expense_tracker.domain.models import ImportBatch

_ALLOWED_TRANSITIONS = {
    ImportStatus.PENDING: {
        ImportStatus.PROCESSING,
        ImportStatus.FAILED,
    },
    ImportStatus.PROCESSING: {
        ImportStatus.COMPLETED,
        ImportStatus.COMPLETED_WITH_ERRORS,
        ImportStatus.FAILED,
    },
    ImportStatus.COMPLETED: set(),
    ImportStatus.COMPLETED_WITH_ERRORS: set(),
    ImportStatus.FAILED: set(),
}


def transition_import_status(
    batch: ImportBatch,
    new_status: ImportStatus,
) -> None:
    """Змінює стан імпорту відповідно до дозволених переходів."""
    allowed_statuses = _ALLOWED_TRANSITIONS[batch.status]

    if new_status not in allowed_statuses:
        raise BusinessRuleViolationError(
            f"Недозволений перехід імпорту: "
            f"{batch.status} -> {new_status}."
        )

    batch.status = new_status


def record_import_result(
    batch: ImportBatch,
    *,
    imported: int = 0,
    skipped: int = 0,
    failed: int = 0,
) -> None:
    """Оновлює лічильники результатів обробки записів."""
    if batch.status != ImportStatus.PROCESSING:
        raise BusinessRuleViolationError(
            "Результати можна додавати лише під час обробки імпорту."
        )

    if any(value < 0 for value in (imported, skipped, failed)):
        raise BusinessRuleViolationError(
            "Кількість записів не може бути від'ємною."
        )

    processed = imported + skipped + failed
    current_processed = (
        batch.imported_records
        + batch.skipped_records
        + batch.failed_records
    )

    if current_processed + processed > batch.total_records:
        raise BusinessRuleViolationError(
            "Кількість оброблених записів перевищує загальну кількість."
        )

    batch.imported_records += imported
    batch.skipped_records += skipped
    batch.failed_records += failed
