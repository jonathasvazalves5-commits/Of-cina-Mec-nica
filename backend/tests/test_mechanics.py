from fastapi.testclient import TestClient


def test_mechanics_are_private_and_can_be_assigned_to_work_orders(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    created = client.post(
        "/api/v1/mechanics",
        json={"name": "  João Silva  "},
        headers=auth_headers,
    )
    assert created.status_code == 201
    mechanic = created.json()
    assert mechanic["name"] == "João Silva"
    assert client.get("/api/v1/mechanics", headers=auth_headers).json() == [mechanic]

    other_auth = client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "another-secure-pass-456"},
    ).json()
    other_headers = {"Authorization": f"Bearer {other_auth['access_token']}"}
    assert client.get("/api/v1/mechanics", headers=other_headers).json() == []

    order_payload = {
        "customer_name": "Ana Silva",
        "vehicle": "Hatch 2020",
        "description": "Revisão do sistema de freios",
        "amount_cents": 100_000,
        "cost_cents": 25_000,
        "mechanic_id": mechanic["id"],
    }
    foreign_assignment = client.post(
        "/api/v1/work-orders",
        json=order_payload,
        headers=other_headers,
    )
    assert foreign_assignment.status_code == 422

    assigned = client.post(
        "/api/v1/work-orders",
        json=order_payload,
        headers=auth_headers,
    )
    assert assigned.status_code == 201
    assert assigned.json()["mechanic_id"] == mechanic["id"]
    assert assigned.json()["mechanic_name"] == "João Silva"
    assert client.get("/api/v1/work-orders", headers=auth_headers).json()[0][
        "mechanic_name"
    ] == "João Silva"


def test_duplicate_mechanic_names_are_rejected(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    first = client.post(
        "/api/v1/mechanics",
        json={"name": "Carlos Souza"},
        headers=auth_headers,
    )
    duplicate = client.post(
        "/api/v1/mechanics",
        json={"name": "Carlos Souza"},
        headers=auth_headers,
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
