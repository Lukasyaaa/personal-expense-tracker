
from pathlib import Path
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    ImportBatchRepository,
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.imports import ImportBatchResponse
from personal_expense_tracker.application.use_cases import (
    ImportBankStatementUseCase,
)
from personal_expense_tracker.domain.enums import ImportFileFormat, WalletRole
from personal_expense_tracker.domain.models import User
from personal_expense_tracker.services import require_wallet_access

router = APIRouter(
    prefix="/api/v1/wallets/{wallet_id}/imports",
    tags=["Імпорт виписок"],
)


def _check_wallet_access(
    wallet_id: UUID,
    user_id: UUID,
    session: Session,
) -> None:
    wallet = WalletRepository(session).get_by_id(wallet_id)

    if wallet is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Гаманець не знайдено.",
        )

    members = WalletMemberRepository(session).list_by_wallet(wallet_id)

    require_wallet_access(
        wallet=wallet,
        user_id=user_id,
        members=members,
        required_role=WalletRole.VIEWER,
    )


@router.post(
    "",
    response_model=ImportBatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Імпорт банківської виписки",
)
async def import_bank_statement(
    wallet_id: UUID,
    income_category_id: UUID = Form(...),
    expense_category_id: UUID = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> ImportBatchResponse:
    """Завантажує та імпортує виписку у форматі CSV або OFX."""
    extension = Path(file.filename or "").suffix.lower()

    formats = {
        ".csv": ImportFileFormat.CSV,
        ".ofx": ImportFileFormat.OFX,
    }

    file_format = formats.get(extension)

    if file_format is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Підтримуються лише файли CSV та OFX.",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Файл виписки порожній.",
        )

    use_case = ImportBankStatementUseCase(
        session=session,
        wallet_repository=WalletRepository(session),
        wallet_member_repository=WalletMemberRepository(session),
        category_repository=CategoryRepository(session),
        transaction_repository=TransactionRepository(session),
        import_batch_repository=ImportBatchRepository(session),
    )

    batch = use_case.execute(
        wallet_id=wallet_id,
        user_id=current_user.id,
        income_category_id=income_category_id,
        expense_category_id=expense_category_id,
        file_name=Path(file.filename or "statement").name,
        file_format=file_format,
        content=content,
    )

    return ImportBatchResponse.model_validate(batch)


@router.get(
    "",
    response_model=list[ImportBatchResponse],
    summary="Отримання історії імпорту",
)
def list_imports(
    wallet_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[ImportBatchResponse]:
    """Повертає історію імпорту банківських виписок гаманця."""
    _check_wallet_access(wallet_id, current_user.id, session)

    batches = ImportBatchRepository(session).list_by_wallet(wallet_id)

    return [
        ImportBatchResponse.model_validate(batch)
        for batch in batches
    ]


@router.get(
    "/{batch_id}",
    response_model=ImportBatchResponse,
    summary="Отримання результату імпорту",
)
def get_import(
    wallet_id: UUID,
    batch_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> ImportBatchResponse:
    """Повертає інформацію про конкретний пакет імпорту."""
    _check_wallet_access(wallet_id, current_user.id, session)

    batch = ImportBatchRepository(session).get_by_id(batch_id)

    if batch is None or batch.wallet_id != wallet_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет імпорту не знайдено.",
        )

    return ImportBatchResponse.model_validate(batch)
