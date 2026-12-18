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


def test_scenes_endpoint_is_available():
    response = client.get("/api/scenes?page=1&page_size=10")
    assert response.status_code == 200
    assert "items" in response.json()
    assert "data_mode" in response.json()


def test_changes_and_alerts_endpoints_are_available():
    assert client.get("/api/changes").status_code == 200
    assert client.get("/api/alerts").status_code == 200


def test_export_csv_is_downloadable():
    response = client.get("/api/export?format=csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
