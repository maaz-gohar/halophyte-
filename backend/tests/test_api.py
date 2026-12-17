from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_exposes_data_mode():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["data_mode"] in {"demo", "processed"}


def test_dashboard_is_demo_labelled():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert response.json()["alerts"]


def test_alert_detail_not_found():
    response = client.get("/api/alerts/does-not-exist")
    assert response.status_code == 404
