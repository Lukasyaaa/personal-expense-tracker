
import hashlib
import hmac
import secrets

_ITERATIONS = 600_000
_ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Створює захищений хеш пароля з випадковою сіллю."""
    if not password:
        raise ValueError("Пароль не може бути порожнім.")

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _ITERATIONS,
    )

    return (
        f"{_ALGORITHM}${_ITERATIONS}"
        f"${salt.hex()}${password_hash.hex()}"
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    """Перевіряє пароль за збереженим хешем."""
    try:
        algorithm, iterations_text, salt_hex, hash_hex = (
            encoded_hash.split("$")
        )
        if algorithm != _ALGORITHM:
            return False

        iterations = int(iterations_text)
        if iterations <= 0:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual_hash, expected_hash)
    except (ValueError, TypeError):
        return False
