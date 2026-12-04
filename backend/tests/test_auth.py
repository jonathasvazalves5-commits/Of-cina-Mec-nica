from datetime import date

from fastapi.testclient import TestClient


def create_account(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secure-password-123"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_registration_login_and_duplicate_email(client: TestClient) -> None:
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "Owner@example.com", "password": "secure-password-123"},
    )
    assert registered.status_code == 201
    assert registered.json()["token_type"] == "bearer"

    duplicate = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "another-password-123"},
    )
    assert duplicate.status_code == 409

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "OWNER@example.com", "password": "secure-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]

    invalid_login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "incorrect-password"},
    )
    assert invalid_login.status_code == 401


def test_protected_endpoints_reject_missing_and_invalid_tokens(client: TestClient) -> None:
    protected_responses = [
        client.get("/api/v1/dashboard"),
        client.get("/api/v1/work-orders"),
        client.get("/api/v1/expenses"),
        client.post("/api/v1/work-orders", json={}),
        client.post("/api/v1/expenses", json={}),
    ]
    invalid_token = client.get(
        "/api/v1/dashboard",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert all(response.status_code == 401 for response in protected_responses)
    assert invalid_token.status_code == 401


def test_account_data_is_isolated_across_dashboard_and_work_orders(
    client: TestClient,
) -> None:
    owner_headers = create_account(client, "owner@example.com")
    other_headers = create_account(client, "other@example.com")

    created = client.post(
        "/api/v1/work-orders",
        json={
            "customer_name": "Ana Silva",
            "vehicle": "Hatch 2020",
            "description": "Revisão do sistema de freios",
            "amount_cents": 100_000,
            "cost_cents": 25_000,
        },
        headers=owner_headers,
    )
    assert created.status_code == 201
    order_id = created.json()["id"]

    owner_expense = client.post(
        "/api/v1/expenses",
        json={
            "title": "Material de limpeza",
            "category": "Operacional",
            "amount_cents": 5_000,
            "incurred_on": date.today().isoformat(),
        },
        headers=owner_headers,
    )
    assert owner_expense.status_code == 201

    other_orders = client.get("/api/v1/work-orders", headers=other_headers)
    other_dashboard = client.get("/api/v1/dashboard", headers=other_headers)
    owner_dashboard = client.get("/api/v1/dashboard", headers=owner_headers)
    other_expenses = client.get("/api/v1/expenses", headers=other_headers)
    cross_account_update = client.patch(
        f"/api/v1/work-orders/{order_id}/status",
        json={"status": "in_progress"},
        headers=other_headers,
    )

    assert other_orders.status_code == 200
    assert other_orders.json() == []
    assert other_dashboard.status_code == 200
    assert other_dashboard.json()["receivables_cents"] == 0
    assert other_dashboard.json()["expenses_cents"] == 0
    assert owner_dashboard.status_code == 200
    assert owner_dashboard.json()["expenses_cents"] == 5_000
    assert other_expenses.status_code == 200
    assert other_expenses.json() == []
    assert cross_account_update.status_code == 404


def test_registration_requires_a_long_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "too-short"},
    )

    assert response.status_code == 422
