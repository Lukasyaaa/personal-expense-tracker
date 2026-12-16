
from fastapi.testclient import TestClient


def register_and_login(
    client: TestClient,
    email: str = "category@example.com",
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


def create_wallet(client: TestClient, token: str) -> str:
    response = client.post(
        "/api/v1/wallets",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Тестовий гаманець"},
    )

    return response.json()["id"]


def test_create_category_returns_created_category(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers=headers,
        json={"name": "Продукти", "type": "expense"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "Продукти"
    assert data["type"] == "expense"
    assert data["wallet_id"] == wallet_id
    assert "id" in data
    assert "created_at" in data


def test_create_category_rejects_missing_token(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        json={"name": "Продукти", "type": "expense"},
    )

    assert response.status_code == 401


def test_create_category_rejects_invalid_type(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Продукти", "type": "unknown"},
    )

    assert response.status_code == 422


def test_create_category_rejects_empty_name(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "   ", "type": "expense"},
    )

    assert response.status_code == 422


def test_create_category_rejects_duplicate_name(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/api/v1/wallets/{wallet_id}/categories"

    first_response = client.post(
        url,
        headers=headers,
        json={"name": "Продукти", "type": "expense"},
    )
    second_response = client.post(
        url,
        headers=headers,
        json={"name": "продукти", "type": "expense"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_list_categories_returns_wallet_categories(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/api/v1/wallets/{wallet_id}/categories"

    client.post(
        url,
        headers=headers,
        json={"name": "Продукти", "type": "expense"},
    )
    client.post(
        url,
        headers=headers,
        json={"name": "Зарплата", "type": "income"},
    )

    response = client.get(url, headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_categories_filters_by_transaction_type(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/api/v1/wallets/{wallet_id}/categories"

    client.post(
        url,
        headers=headers,
        json={"name": "Продукти", "type": "expense"},
    )
    client.post(
        url,
        headers=headers,
        json={"name": "Зарплата", "type": "income"},
    )

    response = client.get(
        url,
        headers=headers,
        params={"transaction_type": "income"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Зарплата"


def test_list_categories_rejects_missing_token(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/categories",
    )

    assert response.status_code == 401


def test_get_category_returns_category(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers=headers,
        json={"name": "Транспорт", "type": "expense"},
    )
    category_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/categories/{category_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == category_id


def test_get_category_rejects_unknown_id(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/categories/"
        "00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_get_category_rejects_access_to_another_users_wallet(
    client: TestClient,
) -> None:
    first_token = register_and_login(
        client,
        email="first-category@example.com",
    )
    second_token = register_and_login(
        client,
        email="second-category@example.com",
    )
    wallet_id = create_wallet(client, first_token)

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers={"Authorization": f"Bearer {second_token}"},
    )

    assert response.status_code == 403
