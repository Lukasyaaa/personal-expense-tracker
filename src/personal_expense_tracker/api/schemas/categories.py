
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from personal_expense_tracker.domain.enums import TransactionType


class CategoryCreateRequest(BaseModel):
    """Містить дані для створення категорії."""

    name: str = Field(min_length=1, max_length=100)
    type: TransactionType


class CategoryResponse(BaseModel):
    """Містить публічні дані категорії."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    wallet_id: UUID
    name: str
    type: TransactionType
    created_at: datetime
