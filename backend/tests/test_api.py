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


def test_analysis_uses_generated_geotiffs_without_uploads():
    response = client.post(
        "/api/analysis",
        data={
            "baseline_date": "2025-01-20",
            "current_date": "2025-12-08",
            "minimum_change_ha": "0.1",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "experimental_local"
    assert payload["geojson"]["properties"]["baseline_filename"].endswith(".tif")
    assert payload["geojson"]["properties"]["current_filename"].endswith(".tif")
