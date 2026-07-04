from fastapi.testclient import TestClient

from procurement_agent.api import app


def test_health_endpoint_returns_service_metadata() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["service"] == "Procurement Research Agent"
