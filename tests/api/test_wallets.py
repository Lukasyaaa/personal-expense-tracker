from fastapi.testclient import TestClient


def register_and_login(
    client: TestClient,
    email: str = "wallet@example.com",
) -> str:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "secure-password",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": "secure-password",
        },
    )

    return response.json()["access_token"]


def test_create_wallet_returns_created_wallet(
    client: TestClient,
) -> None:
    token = register_and_login(client)

    response = client.post(
        "/api/v1/wallets",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Основний гаманець",
            "currency": "UAH",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Основний гаманець"
    assert data["currency"] == "UAH"
    assert "id" in data
    assert "owner_id" in data
    assert "created_at" in data


def test_create_wallet_uses_authenticated_user_as_owner(
    client: TestClient,
) -> None:
    token = register_and_login(client)

    response = client.post(
        "/api/v1/wallets",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Мій гаманець"},
    )

    assert response.status_code == 201

    user_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.json()["owner_id"] == user_response.json()["id"]


def test_create_wallet_rejects_missing_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/wallets",
        json={"name": "Мій гаманець"},
    )

    assert response.status_code == 401


def test_create_wallet_rejects_invalid_data(
    client: TestClient,
) -> None:
    token = register_and_login(client)

    response = client.post(
        "/api/v1/wallets",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "   ", "currency": "UAH"},
    )

    assert response.status_code == 422


def test_list_wallets_returns_only_accessible_wallets(
    client: TestClient,
) -> None:
    token = register_and_login(client)

    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/wallets",
        headers=headers,
        json={"name": "Перший гаманець"},
    )
    client.post(
        "/api/v1/wallets",
        headers=headers,
        json={"name": "Другий гаманець"},
    )

    response = client.get("/api/v1/wallets", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_wallets_rejects_missing_token(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/wallets")

    assert response.status_code == 401


def test_get_wallet_returns_wallet(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/v1/wallets",
        headers=headers,
        json={"name": "Тестовий гаманець"},
    )

    wallet_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/wallets/{wallet_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == wallet_id


def test_get_wallet_rejects_access_to_another_users_wallet(
    client: TestClient,
) -> None:
    first_token = register_and_login(
        client,
        email="first@example.com",
    )
    second_token = register_and_login(
        client,
        email="second@example.com",
    )

    create_response = client.post(
        "/api/v1/wallets",
        headers={"Authorization": f"Bearer {first_token}"},
        json={"name": "Приватний гаманець"},
    )

    wallet_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/wallets/{wallet_id}",
        headers={"Authorization": f"Bearer {second_token}"},
    )

    assert response.status_code == 404


def test_get_wallet_returns_not_found_for_unknown_id(
    client: TestClient,
) -> None:
    token = register_and_login(client)

    response = client.get(
        "/api/v1/wallets/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404