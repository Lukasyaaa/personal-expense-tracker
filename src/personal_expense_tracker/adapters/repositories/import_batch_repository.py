from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.database.models import ImportBatchRecord
from personal_expense_tracker.domain.exceptions import EntityNotFoundError
from personal_expense_tracker.domain.models import ImportBatch

from .mappers import import_batch_to_domain, import_batch_to_record


class ImportBatchRepository:
    """Репозиторій для роботи з пакетами імпорту банківських виписок."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, batch: ImportBatch) -> None:
        """Додає пакет імпорту до поточної транзакції."""
        self.session.add(import_batch_to_record(batch))
        self.session.flush()

    def get_by_id(self, batch_id: UUID) -> ImportBatch | None:
        """Знаходить пакет імпорту за ідентифікатором."""
        record = self.session.get(ImportBatchRecord, batch_id)

        if record is None:
            return None

        return import_batch_to_domain(record)


    def list_by_wallet(self, wallet_id: UUID) -> list[ImportBatch]:
        """Повертає всі пакети імпорту гаманця."""
        statement = (
            select(ImportBatchRecord)
            .where(ImportBatchRecord.wallet_id == wallet_id)
            .order_by(ImportBatchRecord.created_at.desc())
        )
        records = self.session.scalars(statement).all()

        return [import_batch_to_domain(record) for record in records]


    def get_by_file_hash(
        self,
        wallet_id: UUID,
        file_hash: str,
    ) -> ImportBatch | None:
        """Знаходить раніше імпортований файл у межах гаманця."""
        statement = select(ImportBatchRecord).where(
            ImportBatchRecord.wallet_id == wallet_id,
            ImportBatchRecord.file_hash == file_hash,
        )

        record = self.session.scalar(statement)

        if record is None:
            return None

        return import_batch_to_domain(record)

    def update(self, batch: ImportBatch) -> None:
        """Оновлює статус і лічильники пакета імпорту."""
        record = self.session.get(ImportBatchRecord, batch.id)

        if record is None:
            raise EntityNotFoundError(
                "Пакет імпорту не знайдено."
            )

        record.status = batch.status.value
        record.total_records = batch.total_records
        record.imported_records = batch.imported_records
        record.skipped_records = batch.skipped_records
        record.failed_records = batch.failed_records

        self.session.flush()