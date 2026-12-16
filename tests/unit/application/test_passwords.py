
from personal_expense_tracker.application.security import (
    hash_password,
    verify_password,
)


def test_hash_password_creates_different_hashes() -> None:
    first_hash = hash_password("secure-password")
    second_hash = hash_password("secure-password")

    assert first_hash != second_hash


def test_verify_password_accepts_correct_password() -> None:
    password_hash = hash_password("secure-password")

    assert verify_password("secure-password", password_hash)


def test_verify_password_rejects_incorrect_password() -> None:
    password_hash = hash_password("secure-password")

    assert not verify_password("wrong-password", password_hash)


def test_verify_password_rejects_invalid_hash() -> None:
    assert not verify_password("password", "invalid-hash")
