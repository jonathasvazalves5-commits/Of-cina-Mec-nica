from datetime import date

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_work_order_validates_input_and_enforces_status_transitions(client: TestClient) -> None:
    invalid = client.post(
        "/api/v1/work-orders",
        json={
            "customer_name": "Ana",
            "vehicle": "Hatch 2020",
            "description": "Troca de óleo",
            "amount_cents": 0,
            "cost_cents": 100,
        },
    )
    assert invalid.status_code == 422

    created = client.post(
        "/api/v1/work-orders",
        json={
            "customer_name": "Ana Silva",
            "vehicle": "Hatch 2020",
            "description": "Revisão do sistema de freios",
            "amount_cents": 100_000,
            "cost_cents": 25_000,
        },
    )
    assert created.status_code == 201
    order_id = created.json()["id"]

    skipped = client.patch(
        f"/api/v1/work-orders/{order_id}/status",
        json={"status": "completed"},
    )
    assert skipped.status_code == 409

    started = client.patch(
        f"/api/v1/work-orders/{order_id}/status",
        json={"status": "in_progress"},
    )
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"

    completed = client.patch(
        f"/api/v1/work-orders/{order_id}/status",
        json={"status": "completed"},
    )
    assert completed.status_code == 200

    reopen = client.patch(
        f"/api/v1/work-orders/{order_id}/status",
        json={"status": "open"},
    )
    assert reopen.status_code == 409


def test_dashboard_subtracts_parts_and_expenses_from_completed_revenue(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/v1/work-orders",
        json={
            "customer_name": "João Costa",
            "vehicle": "Sedan 2021",
            "description": "Manutenção preventiva",
            "amount_cents": 100_000,
            "cost_cents": 25_000,
        },
    )
    order_id = created.json()["id"]
    client.patch(f"/api/v1/work-orders/{order_id}/status", json={"status": "in_progress"})
    client.patch(f"/api/v1/work-orders/{order_id}/status", json={"status": "completed"})
    expense = client.post(
        "/api/v1/expenses",
        json={
            "title": "Material de limpeza",
            "category": "Operacional",
            "amount_cents": 5_000,
            "incurred_on": date.today().isoformat(),
        },
    )
    assert expense.status_code == 201

    response = client.get("/api/v1/dashboard")

    assert response.status_code == 200
    assert response.json() == {
        "revenue_cents": 100_000,
        "expenses_cents": 5_000,
        "parts_cost_cents": 25_000,
        "profit_cents": 70_000,
        "receivables_cents": 0,
        "completed_orders": 1,
    }
