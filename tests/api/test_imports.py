
from fastapi.testclient import TestClient


def register_and_login(
    client: TestClient,
    email: str = "import-api@example.com",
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

    assert response.status_code == 201
    return response.json()["id"]


def create_categories(
    client: TestClient,
    token: str,
    wallet_id: str,
) -> tuple[str, str]:
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/api/v1/wallets/{wallet_id}/categories"

    income_response = client.post(
        url,
        headers=headers,
        json={"name": "Зарплата", "type": "income"},
    )
    expense_response = client.post(
        url,
        headers=headers,
        json={"name": "Продукти", "type": "expense"},
    )

    assert income_response.status_code == 201
    assert expense_response.status_code == 201

    return (
        income_response.json()["id"],
        expense_response.json()["id"],
    )


def create_csv_content() -> bytes:
    return (
        b"date,amount,description,type,external_id,currency\n"
        b"2026-12-01,-100,Groceries,expense,TXN-001,UAH\n"
        b"2026-12-02,5000,Salary,income,TXN-002,UAH\n"
    )


def upload_statement(
    client: TestClient,
    wallet_id: str,
    token: str,
    category_ids: tuple[str, str],
    content: bytes | None = None,
):
    income_category_id, expense_category_id = category_ids

    return client.post(
        f"/api/v1/wallets/{wallet_id}/imports",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "income_category_id": income_category_id,
            "expense_category_id": expense_category_id,
        },
        files={
            "file": (
                "statement.csv",
                content if content is not None else create_csv_content(),
                "text/csv",
            )
        },
    )


def test_import_csv_returns_import_batch(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    category_ids = create_categories(client, token, wallet_id)

    response = upload_statement(
        client,
        wallet_id,
        token,
        category_ids,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["wallet_id"] == wallet_id
    assert data["file_name"] == "statement.csv"
    assert data["file_format"] == "csv"
    assert data["status"] == "completed"
    assert data["total_records"] == 2
    assert data["imported_records"] == 2
    assert data["skipped_records"] == 0
    assert data["failed_records"] == 0
    assert "id" in data


def test_import_rejects_unsupported_file_format(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    category_ids = create_categories(client, token, wallet_id)

    response = client.post(
        f"/api/v1/wallets/{wallet_id}/imports",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "income_category_id": category_ids[0],
            "expense_category_id": category_ids[1],
        },
        files={
            "file": (
                "statement.txt",
                b"unsupported content",
                "text/plain",
            )
        },
    )

    assert response.status_code == 422


def test_import_rejects_missing_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/wallets/00000000-0000-0000-0000-000000000000/imports",
        data={
            "income_category_id": "00000000-0000-0000-0000-000000000001",
            "expense_category_id": "00000000-0000-0000-0000-000000000002",
        },
        files={
            "file": (
                "statement.csv",
                create_csv_content(),
                "text/csv",
            )
        },
    )

    assert response.status_code == 401


def test_list_imports_returns_wallet_import_history(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    category_ids = create_categories(client, token, wallet_id)
    headers = {"Authorization": f"Bearer {token}"}

    upload_response = upload_statement(
        client,
        wallet_id,
        token,
        category_ids,
    )
    assert upload_response.status_code == 201

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/imports",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == upload_response.json()["id"]


def test_get_import_returns_import_batch(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    category_ids = create_categories(client, token, wallet_id)
    headers = {"Authorization": f"Bearer {token}"}

    upload_response = upload_statement(
        client,
        wallet_id,
        token,
        category_ids,
    )
    batch_id = upload_response.json()["id"]

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/imports/{batch_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == batch_id
    assert response.json()["status"] == "completed"


def test_get_import_rejects_unknown_id(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)

    response = client.get(
        f"/api/v1/wallets/{wallet_id}/imports/"
        "00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_import_rejects_repeated_file(
    client: TestClient,
) -> None:
    token = register_and_login(client)
    wallet_id = create_wallet(client, token)
    category_ids = create_categories(client, token, wallet_id)

    first_response = upload_statement(
        client,
        wallet_id,
        token,
        category_ids,
    )
    second_response = upload_statement(
        client,
        wallet_id,
        token,
        category_ids,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
