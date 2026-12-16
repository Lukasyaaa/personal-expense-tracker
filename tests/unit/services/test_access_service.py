
from uuid import uuid4

import pytest

from personal_expense_tracker.domain.enums import WalletRole
from personal_expense_tracker.domain.exceptions import AccessDeniedError
from personal_expense_tracker.domain.models import Wallet, WalletMember
from personal_expense_tracker.services.access_service import (
    get_wallet_role,
    has_wallet_access,
    require_wallet_access,
)


def test_owner_has_owner_role() -> None:
    owner_id = uuid4()
    wallet = Wallet(owner_id=owner_id, name="Main")

    assert get_wallet_role(wallet, owner_id, []) == WalletRole.OWNER


def test_member_role_is_detected() -> None:
    wallet = Wallet(owner_id=uuid4(), name="Main")
    user_id = uuid4()
    member = WalletMember(
        wallet_id=wallet.id,
        user_id=user_id,
        role=WalletRole.EDITOR,
    )

    assert get_wallet_role(wallet, user_id, [member]) == WalletRole.EDITOR


def test_unknown_user_has_no_role() -> None:
    wallet = Wallet(owner_id=uuid4(), name="Main")

    assert get_wallet_role(wallet, uuid4(), []) is None


@pytest.mark.parametrize(
    ("actual_role", "required_role", "expected"),
    [
        (WalletRole.VIEWER, WalletRole.VIEWER, True),
        (WalletRole.VIEWER, WalletRole.EDITOR, False),
        (WalletRole.EDITOR, WalletRole.VIEWER, True),
        (WalletRole.EDITOR, WalletRole.EDITOR, True),
        (WalletRole.EDITOR, WalletRole.OWNER, False),
        (WalletRole.OWNER, WalletRole.OWNER, True),
    ],
)
def test_role_hierarchy(
    actual_role: WalletRole,
    required_role: WalletRole,
    expected: bool,
) -> None:
    wallet = Wallet(owner_id=uuid4(), name="Main")

    if actual_role == WalletRole.OWNER:
        user_id = wallet.owner_id
        members = []
    else:
        user_id = uuid4()
        members = [
            WalletMember(
                wallet_id=wallet.id,
                user_id=user_id,
                role=actual_role,
            )
        ]

    assert (
        has_wallet_access(wallet, user_id, members, required_role)
        is expected
    )


def test_rejects_insufficient_access() -> None:
    wallet = Wallet(owner_id=uuid4(), name="Main")
    user_id = uuid4()
    member = WalletMember(
        wallet_id=wallet.id,
        user_id=user_id,
        role=WalletRole.VIEWER,
    )

    with pytest.raises(AccessDeniedError):
        require_wallet_access(
            wallet,
            user_id,
            [member],
            WalletRole.EDITOR,
        )


def test_allows_sufficient_access() -> None:
    wallet = Wallet(owner_id=uuid4(), name="Main")

    require_wallet_access(
        wallet,
        wallet.owner_id,
        [],
        WalletRole.OWNER,
    )
