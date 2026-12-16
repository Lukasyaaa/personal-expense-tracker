from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from personal_expense_tracker.domain.enums import TransactionType


class TransactionCreateRequest(BaseModel):
    """Містить дані для створення фінансової операції."""

    category_id: UUID
    amount: Decimal = Field(gt=0)
    type: TransactionType
    transaction_date: date
    description: str = Field(default="", max_length=500)
    external_id: str | None = Field(default=None, max_length=255)


class TransactionResponse(BaseModel):
    """Містить публічні дані фінансової операції."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    wallet_id: UUID
    category_id: UUID
    amount: Decimal
    type: TransactionType
    transaction_date: date
    currency: str
    description: str
    external_id: str | None
    deduplication_key: str | None
    import_batch_id: UUID | None
    created_at: datetime