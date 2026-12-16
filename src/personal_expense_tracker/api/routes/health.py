
from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health",
    tags=["Стан застосунку"],
    summary="Перевірка стану застосунку",
)
def health_check() -> dict[str, str]:
    """Повертає поточний стан API."""
    return {"status": "ok"}
