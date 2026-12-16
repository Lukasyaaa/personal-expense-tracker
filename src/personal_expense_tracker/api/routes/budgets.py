
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import (
    BudgetRepository,
    WalletMemberRepository,
    WalletRepository,
)
from personal_expense_tracker.api.dependencies import (
    get_current_user,
    get_db_session,
)
from personal_expense_tracker.api.schemas.budgets import (
    BudgetCreateRequest,
    BudgetResponse,
    BudgetSummaryResponse,
)
from personal_expense_tracker.application.use_cases import (
    CreateBudgetUseCase,
    GetBudgetSummaryUseCase,
)
from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.models import User
from personal_expense_tracker.services import require_wallet_access

router = APIRouter(
    prefix="/api/v1/wallets/{wallet_id}/budgets",
    tags=["Бюджети"],
)


@router.post(
    "",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Створення бюджету",
)
def create_budget(
    wallet_id: UUID,
    payload: BudgetCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> BudgetResponse:
    """Створює бюджет для категорії витрат."""
    budget = CreateBudgetUseCase(session).execute(
        wallet_id=wallet_id,
        user_id=current_user.id,
        category_id=payload.category_id,
        limit_amount=payload.limit_amount,
        period_start=payload.period_start,
        period_end=payload.period_end,
    )

    return BudgetResponse.model_validate(budget)


@router.get(
    "",
    response_model=list[BudgetResponse],
    summary="Отримання бюджетів гаманця",
)
def list_budgets(
    wallet_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[BudgetResponse]:
    """Повертає всі бюджети доступного гаманця."""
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

    budgets = BudgetRepository(session).list_by_wallet(wallet_id)

    return [
        BudgetResponse.model_validate(budget)
        for budget in budgets
    ]


@router.get(
    "/{budget_id}/summary",
    response_model=BudgetSummaryResponse,
    summary="Отримання зведення бюджету",
)
def get_budget_summary(
    wallet_id: UUID,
    budget_id: UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> BudgetSummaryResponse:
    """Повертає витрати, залишок і стан бюджету."""
    budget = BudgetRepository(session).get_by_id(budget_id)

    if budget is None or budget.wallet_id != wallet_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Бюджет не знайдено.",
        )

    summary = GetBudgetSummaryUseCase(session).execute(
        budget_id=budget_id,
        user_id=current_user.id,
    )

    return BudgetSummaryResponse(
        budget=BudgetResponse.model_validate(summary.budget),
        spent_amount=summary.spent_amount,
        remaining_amount=summary.remaining_amount,
        is_exceeded=summary.is_exceeded,
    )
