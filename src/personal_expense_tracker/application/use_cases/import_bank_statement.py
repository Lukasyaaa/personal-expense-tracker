
import hashlib
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.importers.factory import parse_statement
from personal_expense_tracker.adapters.importers.schemas import StatementFormatError
from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    ImportBatchRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.domain.enums import (
    ImportFileFormat,
    ImportStatus,
    TransactionType,
    WalletRole,
)
from personal_expense_tracker.domain.exceptions import (
    BusinessRuleViolationError,
    DomainValidationError,
    DuplicateImportError,
    EntityNotFoundError,
)
from personal_expense_tracker.domain.models import ImportBatch, Transaction
from personal_expense_tracker.services.access_service import (
    require_wallet_access,
)
from personal_expense_tracker.services.import_service import (
    record_import_result,
    transition_import_status,
)
from personal_expense_tracker.services.transaction_service import (
    validate_transaction_category,
)


class ImportBankStatementUseCase:
    """Імпортує банківську виписку до фінансового гаманця."""

    def __init__(
        self,
        session: Session,
        wallet_repository: WalletRepository,
        wallet_member_repository: WalletMemberRepository,
        category_repository: CategoryRepository,
        transaction_repository: TransactionRepository,
        import_batch_repository: ImportBatchRepository,
    ) -> None:
        self.session = session
        self.wallet_repository = wallet_repository
        self.wallet_member_repository = wallet_member_repository
        self.category_repository = category_repository
        self.transaction_repository = transaction_repository
        self.import_batch_repository = import_batch_repository

    @staticmethod
    def _make_deduplication_key(transaction: Transaction) -> str:
        """Створює стабільний ключ для транзакції без зовнішнього ID."""
        source = "|".join(
            (
                str(transaction.wallet_id),
                transaction.type.value,
                str(transaction.amount),
                transaction.currency,
                transaction.transaction_date.isoformat(),
                transaction.description.strip().casefold(),
            )
        )

        return hashlib.sha256(source.encode("utf-8")).hexdigest()

    @staticmethod
    def _is_duplicate_constraint(error: IntegrityError) -> bool:
        """Визначає, чи спричинена помилка порушенням унікальності."""
        original_error = error.orig
        diagnostic = getattr(original_error, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)

        if constraint_name in {
            "uq_transactions_wallet_external_id",
            "uq_transactions_wallet_deduplication_key",
        }:
            return True

        error_message = str(original_error)

        return any(
            constraint_name in error_message
            for constraint_name in (
                "uq_transactions_wallet_external_id",
                "uq_transactions_wallet_deduplication_key",
            )
        )

    def _mark_batch_as_failed(self, batch: ImportBatch) -> None:
        """Фіксує невдалий пакет після відкату транзакції імпорту."""
        batch.status = ImportStatus.PROCESSING
        batch.imported_records = 0
        batch.skipped_records = 0
        batch.failed_records = batch.total_records

        transition_import_status(batch, ImportStatus.FAILED)
        self.import_batch_repository.update(batch)
        self.session.commit()

    def execute(
        self,
        *,
        wallet_id: UUID,
        user_id: UUID,
        income_category_id: UUID,
        expense_category_id: UUID,
        file_name: str,
        file_format: ImportFileFormat,
        content: bytes,
    ) -> ImportBatch:
        """Імпортує записи з банківської виписки до гаманця."""

        wallet = self.wallet_repository.get_by_id(wallet_id)

        if wallet is None:
            raise EntityNotFoundError("Гаманець не знайдено.")

        members = self.wallet_member_repository.list_by_wallet(wallet_id)

        require_wallet_access(
            wallet,
            user_id,
            members,
            WalletRole.EDITOR,
        )

        income_category = self.category_repository.get_by_id(
            income_category_id
        )
        expense_category = self.category_repository.get_by_id(
            expense_category_id
        )

        if income_category is None or expense_category is None:
            raise EntityNotFoundError("Категорію не знайдено.")

        if (
            income_category.wallet_id != wallet_id
            or income_category.type is not TransactionType.INCOME
        ):
            raise BusinessRuleViolationError(
                "Категорія доходів повинна належати вибраному гаманцю "
                "та мати тип income."
            )

        if (
            expense_category.wallet_id != wallet_id
            or expense_category.type is not TransactionType.EXPENSE
        ):
            raise BusinessRuleViolationError(
                "Категорія витрат повинна належати вибраному гаманцю "
                "та мати тип expense."
            )

        file_hash = hashlib.sha256(content).hexdigest()

        existing_batch = self.import_batch_repository.get_by_file_hash(
            wallet_id,
            file_hash,
        )

        if existing_batch is not None:
            raise DuplicateImportError(
                "Цю банківську виписку вже було імпортовано."
            )

        batch = ImportBatch(
            wallet_id=wallet_id,
            uploaded_by_user_id=user_id,
            file_name=file_name,
            file_format=file_format,
            file_hash=file_hash,
        )

        transition_import_status(batch, ImportStatus.PROCESSING)

        try:
            self.import_batch_repository.add(batch)
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()

            if "uq_import_batches_wallet_file_hash" in str(error.orig):
                raise DuplicateImportError(
                    "Цю банківську виписку вже було імпортовано."
                ) from error

            raise

        try:
            with self.session.begin():
                records = parse_statement(
                    content,
                    file_format,
                    default_currency=wallet.currency,
                )

                for record in records:
                    batch.total_records += 1

                    if record.error is not None:
                        record_import_result(batch, failed=1)
                        continue

                    parsed_transaction = record.transaction

                    if parsed_transaction is None:
                        record_import_result(batch, failed=1)
                        continue

                    category = (
                        income_category
                        if parsed_transaction.type is TransactionType.INCOME
                        else expense_category
                    )

                    try:
                        transaction = Transaction(
                            wallet_id=wallet_id,
                            category_id=category.id,
                            amount=parsed_transaction.amount,
                            type=parsed_transaction.type,
                            transaction_date=(
                                parsed_transaction.transaction_date
                            ),
                            currency=parsed_transaction.currency,
                            description=parsed_transaction.description,
                            external_id=parsed_transaction.external_id,
                            import_batch_id=batch.id,
                        )

                        if transaction.external_id is None:
                            transaction.deduplication_key = (
                                self._make_deduplication_key(transaction)
                            )

                        validate_transaction_category(
                            transaction,
                            category,
                        )

                    except (
                        DomainValidationError,
                        BusinessRuleViolationError,
                        ValueError,
                    ):
                        record_import_result(batch, failed=1)
                        continue

                    duplicate = self.transaction_repository.find_duplicate(
                        wallet_id,
                        transaction.external_id,
                        transaction.deduplication_key,
                    )

                    if duplicate is not None:
                        record_import_result(batch, skipped=1)
                        continue

                    try:
                        with self.session.begin_nested():
                            self.transaction_repository.add(transaction)

                    except IntegrityError as error:
                        if self._is_duplicate_constraint(error):
                            record_import_result(batch, skipped=1)
                        else:
                            record_import_result(batch, failed=1)

                        continue

                    record_import_result(batch, imported=1)

                final_status = (
                    ImportStatus.COMPLETED_WITH_ERRORS
                    if batch.failed_records > 0
                    else ImportStatus.COMPLETED
                )

                transition_import_status(batch, final_status)
                self.import_batch_repository.update(batch)

        except StatementFormatError:
            self.session.rollback()
            self._mark_batch_as_failed(batch)
            return batch

        except Exception:
            self.session.rollback()
            self._mark_batch_as_failed(batch)
            raise

        return batch
