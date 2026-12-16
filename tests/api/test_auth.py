
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from personal_expense_tracker.adapters.repositories import UserRepository


def test_register_user_returns_created_user(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Test@Example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "test@example.com"
    assert "id" in data
    assert "created_at" in data
    assert "password_hash" not in data


def test_register_user_saves_password_hash(
    client: TestClient,
    db_session: Session,
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "secure-password",
        },
    )

    user = UserRepository(db_session).get_by_email("test@example.com")

    assert user is not None
    assert user.password_hash != "secure-password"


def test_register_user_rejects_duplicate_email(
    client: TestClient,
) -> None:
    payload = {
        "email": "test@example.com",
        "password": "secure-password",
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )
    second_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_user_rejects_invalid_email(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "invalid-email",
            "password": "secure-password",
        },
    )

    assert response.status_code == 422


def test_register_user_rejects_short_password(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_register_user_rejects_missing_fields(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com"},
    )

    assert response.status_code == 422

def test_login_user_returns_access_token(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "secure-password",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"


def test_login_user_rejects_invalid_password(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "secure-password",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_login_user_rejects_unknown_email(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "unknown@example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 401


def test_get_current_user_returns_profile(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "secure-password",
        },
    )

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "secure-password",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"
    assert "password_hash" not in response.json()


def test_get_current_user_rejects_missing_token(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_get_current_user_rejects_invalid_token(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401