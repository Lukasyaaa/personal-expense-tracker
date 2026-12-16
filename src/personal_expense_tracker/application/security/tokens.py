from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from personal_expense_tracker.config import get_settings

_ALGORITHM = "HS256"


def create_access_token(user_id: UUID) -> str:
    """Створює JWT-токен доступу для користувача."""
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=_ALGORITHM,
    )


def decode_access_token(token: str) -> UUID | None:
    """Перевіряє JWT і повертає ідентифікатор користувача."""
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[_ALGORITHM],
        )
        subject = payload.get("sub")

        if not isinstance(subject, str):
            return None

        return UUID(subject)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None