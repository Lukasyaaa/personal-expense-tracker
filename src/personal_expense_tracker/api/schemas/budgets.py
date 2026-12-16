
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BudgetCreateRequest(BaseModel):
    """Дані для створення бюджету."""

    category_id: UUID
    limit_amount: Decimal = Field(gt=0)
    period_start: date
    period_end: date


class BudgetResponse(BaseModel):
    """Дані бюджету."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    wallet_id: UUID
    category_id: UUID
    limit_amount: Decimal
    period_start: date
    period_end: date
    created_at: datetime


class BudgetSummaryResponse(BaseModel):
    """Зведена інформація про використання бюджету."""

    budget: BudgetResponse
    spent_amount: Decimal
    remaining_amount: Decimal
    is_exceeded: bool
