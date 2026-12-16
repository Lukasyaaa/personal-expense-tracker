from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    TransactionRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.transactions import (
    TransactionCreateRequest,
    TransactionResponse,
)
from personal_expense_tracker.application.use_cases import (
    CreateTransactionUseCase,
)
from personal_expense_tracker.domain.enums import TransactionType, WalletRole
from personal_expense_tracker.domain.models import User
from personal_expense_tracker.services import require_wallet_access

router = APIRouter(
    prefix="/api/v1/wallets/{wallet_id}/transactions",
    tags=["Транзакції"],
)


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Створення фінансової операції",
)
def create_transaction(
    wallet_id: UUID,
    payload: TransactionCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> TransactionResponse:
    transaction = CreateTransactionUseCase(session).execute(
        wallet_id=wallet_id,
        user_id=current_user.id,
        category_id=payload.category_id,
        amount=payload.amount,
        transaction_type=payload.type,
        transaction_date=payload.transaction_date,
        description=payload.description,
        external_id=payload.external_id,
    )

    return TransactionResponse.model_validate(transaction)


@router.get(
    "",
    response_model=list[TransactionResponse],
    summary="Отримання списку транзакцій гаманця",
)
def list_transactions(
    wallet_id: UUID,
    category_id: UUID | None = Query(default=None),
    transaction_type: TransactionType | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[TransactionResponse]:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Початкова дата не може бути пізнішою за кінцеву.",
        )

    wallet = WalletRepository(session).get_by_id(wallet_id)

    if wallet is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Гаманець не знайдено.",
        )

    members = WalletMemberRepository(session).list_by_wallet(wallet_id)

    require_wallet_access(
        wallet=wallet,
        user_id=current_user.id,
        members=members,
        required_role=WalletRole.VIEWER,
    )

    transactions = TransactionRepository(session).list_by_wallet(
        wallet_id,
        category_id=category_id,
        transaction_type=transaction_type,
        date_from=date_from,
        date_to=date_to,
    )

    return [
        TransactionResponse.model_validate(transaction)
        for transaction in transactions
    ]