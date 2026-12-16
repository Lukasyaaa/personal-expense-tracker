from fastapi.testclient import TestClient


def register_and_login(
    client: TestClient,
    email: str = "transactions@example.com",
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


def create_wallet_and_category(
    client: TestClient,
    headers: dict[str, str],
) -> tuple[str, str]:
    wallet_response = client.post(
        "/api/v1/wallets",
        headers=headers,
        json={"name": "Тестовий гаманець"},
    )

    wallet_id = wallet_response.json()["id"]

    category_response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers=headers,
        json={
            "name": "Продукти",
            "type": "expense",
        },
    )

    category_id = category_response.json()["id"]

    return wallet_id, category_id


def test_create_transaction_returns_created_transaction(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    wallet_id, category_id = create_wallet_and_category(
        client,
        headers,
    )

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/transactions",
        headers=headers,
        json={
            "category_id": category_id,
            "amount": "1500.00",
            "type": "expense",
            "transaction_date": "2026-12-16",
            "description": "Покупка продуктів",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["wallet_id"] == wallet_id
    assert data["category_id"] == category_id
    assert data["amount"] == "1500.00"
    assert data["type"] == "expense"
    assert data["description"] == "Покупка продуктів"
    assert data["currency"] == "UAH"
    assert "id" in data
    assert "created_at" in data


def test_list_transactions_returns_wallet_transactions(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    wallet_id, category_id = create_wallet_and_category(
        client,
        headers,
    )

    client.post(
        f"/api/v1/wallets/{wallet_id}/transactions",
        headers=headers,
        json={
            "category_id": category_id,
            "amount": "1500.00",
            "type": "expense",
            "transaction_date": "2026-12-16",
        },
    )

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/transactions",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["amount"] == "1500.00"


def test_list_transactions_filters_by_type(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    wallet_id, expense_category_id = create_wallet_and_category(
        client,
        headers,
    )

    income_category_response = client.post(
        f"/api/v1/wallets/{wallet_id}/categories",
        headers=headers,
        json={
            "name": "Зарплата",
            "type": "income",
        },
    )

    income_category_id = income_category_response.json()["id"]

    for category_id, transaction_type, amount in [
        (expense_category_id, "expense", "1500.00"),
        (income_category_id, "income", "25000.00"),
    ]:
        client.post(
            f"/api/v1/wallets/{wallet_id}/transactions",
            headers=headers,
            json={
                "category_id": category_id,
                "amount": amount,
                "type": transaction_type,
                "transaction_date": "2026-12-16",
            },
        )

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/transactions",
        headers=headers,
        params={"transaction_type": "expense"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["type"] == "expense"


def test_create_transaction_rejects_missing_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/wallets/00000000-0000-0000-0000-000000000000/transactions",
        json={
            "category_id": "00000000-0000-0000-0000-000000000000",
            "amount": "100.00",
            "type": "expense",
            "transaction_date": "2026-12-16",
        },
    )

    assert response.status_code == 401


def test_create_transaction_rejects_invalid_amount(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    wallet_id, category_id = create_wallet_and_category(
        client,
        headers,
    )

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/transactions",
        headers=headers,
        json={
            "category_id": category_id,
            "amount": "-100.00",
            "type": "expense",
            "transaction_date": "2026-12-16",
        },
    )

    assert response.status_code == 422