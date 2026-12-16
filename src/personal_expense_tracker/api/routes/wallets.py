from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.wallets import (
    WalletCreateRequest,
    WalletResponse,
)
from personal_expense_tracker.application.use_cases import CreateWalletUseCase
from personal_expense_tracker.domain.models import User
from personal_expense_tracker.services.access_service import get_wallet_role

router = APIRouter(prefix="/api/v1/wallets", tags=["Гаманці"])


@router.post(
    "",
    response_model=WalletResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Створення гаманця",
)
def create_wallet(
    payload: WalletCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WalletResponse:
    wallet = CreateWalletUseCase(session).execute(
        owner_id=current_user.id,
        name=payload.name,
        currency=payload.currency,
    )
    return WalletResponse.model_validate(wallet)


@router.get(
    "",
    response_model=list[WalletResponse],
    summary="Отримання списку гаманців",
)
def list_wallets(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[WalletResponse]:
    wallets = WalletRepository(session).list_for_user(current_user.id)
    return [
        WalletResponse.model_validate(wallet)
        for wallet in wallets
    ]


@router.get(
    "/{wallet_id}",
    response_model=WalletResponse,
    summary="Отримання гаманця за ідентифікатором",
)
def get_wallet(
    wallet_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WalletResponse:
    wallet = WalletRepository(session).get_by_id(wallet_id)

    if wallet is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Гаманець не знайдено.",
        )

    members = WalletMemberRepository(session).list_by_wallet(wallet.id)
    role = get_wallet_role(wallet, current_user.id, members)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Гаманець не знайдено.",
        )

    return WalletResponse.model_validate(wallet)