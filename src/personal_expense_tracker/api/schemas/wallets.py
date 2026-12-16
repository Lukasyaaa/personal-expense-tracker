from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WalletCreateRequest(BaseModel):
    """Містить дані для створення фінансового гаманця."""

    name: str = Field(min_length=1, max_length=100)
    currency: str = Field(default="UAH", min_length=3, max_length=3)


class WalletResponse(BaseModel):
    """Містить публічні дані фінансового гаманця."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    name: str
    currency: str
    created_at: datetime