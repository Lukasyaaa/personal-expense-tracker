from uuid import UUID

from fastapi.testclient import TestClient


def test_health_check_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_request_id_is_returned_in_response(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]


def test_request_id_from_header_is_preserved(client: TestClient) -> None:
    request_id = "12345678-1234-5678-1234-567812345678"

    response = client.get(
        "/health",
        headers={"X-Request-ID": request_id},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id


def test_invalid_request_id_is_replaced(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "invalid-request-id"},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "invalid-request-id"

    UUID(response.headers["X-Request-ID"])

def test_openapi_schema_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == "Трекер особистих витрат"
    assert "/health" in schema["paths"]
    assert "/api/v1/auth/register" in schema["paths"]
