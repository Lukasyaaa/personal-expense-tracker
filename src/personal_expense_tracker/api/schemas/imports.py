
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from personal_expense_tracker.domain.enums import ImportFileFormat, ImportStatus


class ImportBatchResponse(BaseModel):
    """Інформація про пакет імпорту банківської виписки."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    wallet_id: UUID
    uploaded_by_user_id: UUID
    file_name: str
    file_format: ImportFileFormat
    file_hash: str
    status: ImportStatus
    total_records: int
    imported_records: int
    skipped_records: int
    failed_records: int
    created_at: datetime
