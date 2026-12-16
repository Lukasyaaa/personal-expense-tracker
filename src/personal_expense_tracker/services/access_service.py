
from collections.abc import Iterable

from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.exceptions import AccessDeniedError
from personal_expense_tracker.domain.models import Wallet, WalletMember

_ROLE_PRIORITY = {
    WalletRole.VIEWER: 1,
    WalletRole.EDITOR: 2,
    WalletRole.OWNER: 3,
}


def get_wallet_role(
    wallet: Wallet,
    user_id: object,
    members: Iterable[WalletMember],
) -> WalletRole | None:
    """Повертає роль користувача в межах гаманця."""
    if wallet.owner_id == user_id:
        return WalletRole.OWNER

    for member in members:
        if member.wallet_id == wallet.id and member.user_id == user_id:
            return member.role

    return None


def has_wallet_access(
    wallet: Wallet,
    user_id: object,
    members: Iterable[WalletMember],
    required_role: WalletRole,
) -> bool:
    """Перевіряє наявність необхідного рівня доступу."""
    actual_role = get_wallet_role(wallet, user_id, members)

    if actual_role is None:
        return False

    return _ROLE_PRIORITY[actual_role] >= _ROLE_PRIORITY[required_role]


def require_wallet_access(
    wallet: Wallet,
    user_id: object,
    members: Iterable[WalletMember],
    required_role: WalletRole,
) -> None:
    """Забороняє виконання дії без необхідного рівня доступу."""
    if not has_wallet_access(wallet, user_id, members, required_role):
        raise AccessDeniedError(
            "Недостатньо прав для виконання цієї операції."
        )
