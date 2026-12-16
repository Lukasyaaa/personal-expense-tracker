
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    CategoryRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.categories import (
    CategoryCreateRequest,
    CategoryResponse,
)
from personal_expense_tracker.application.use_cases import (
    CreateCategoryUseCase,
)
from personal_expense_tracker.domain.enums import TransactionType, WalletRole
from personal_expense_tracker.domain.models import User
from personal_expense_tracker.services import require_wallet_access

router = APIRouter(
    prefix="/api/v1/wallets/{wallet_id}/categories",
    tags=["Категорії"],
)


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Створення категорії",
)
def create_category(
    wallet_id: UUID,
    payload: CategoryCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> CategoryResponse:
    """Створює категорію доходів або витрат."""
    category = CreateCategoryUseCase(session).execute(
        wallet_id=wallet_id,
        user_id=current_user.id,
        name=payload.name,
        transaction_type=payload.type,
    )
    return CategoryResponse.model_validate(category)


@router.get(
    "",
    response_model=list[CategoryResponse],
    summary="Отримання категорій гаманця",
)
def list_categories(
    wallet_id: UUID,
    transaction_type: TransactionType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[CategoryResponse]:
    """Повертає категорії гаманця з необов'язковою фільтрацією."""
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

    categories = CategoryRepository(session).list_by_wallet(
        wallet_id=wallet_id,
        transaction_type=transaction_type,
    )

    return [
        CategoryResponse.model_validate(category)
        for category in categories
    ]


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Отримання категорії за ідентифікатором",
)
def get_category(
    wallet_id: UUID,
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> CategoryResponse:
    """Повертає категорію за її ідентифікатором."""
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

    category = CategoryRepository(session).get_by_id(category_id)

    if category is None or category.wallet_id != wallet_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категорію не знайдено.",
        )

    return CategoryResponse.model_validate(category)
