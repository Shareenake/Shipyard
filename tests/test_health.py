from fastapi.testclient import TestClient

from shipyard.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["application"] == "Shipyard"
    assert data["environment"] == "development"