import json
from pathlib import Path
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db import connection, is_sqlite


client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_database():
    with connection() as conn:
        for table in (
            "alert_notes", "alerts", "changes", "relationships",
            "channel_segments", "channel_maps", "mangrove_maps",
            "scene_products", "scenes", "pipeline_runs",
        ):
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
    yield


def test_empty_endpoint_shapes():
    assert client.get("/api/health").json()["data_mode"] == "empty"
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["data_mode"] == "empty"
    assert dashboard["trend"] == []
    assert dashboard["mangrove"]["area_ha"] is None
    scenes = client.get("/api/scenes").json()
    assert scenes == {"data_mode": "empty", "items": [], "total": 0}
    assert client.get("/api/changes").json()["features"] == []
    alerts = client.get("/api/alerts").json()
    assert alerts["items"] == [] and alerts["total"] == 0


def test_aoi_and_evaluation_empty_shapes():
    aoi = client.get("/api/aoi").json()
    assert aoi["type"] == "FeatureCollection"
    evaluation = client.get("/api/evaluation").json()
    assert set(evaluation) == {"mapping_results", "tide_validation", "changes_eval"}


def test_populated_filters_pagination_and_detail():
    with connection() as conn:
        conn.execute(
            "INSERT INTO scenes (id, scene_id, acquired_at_utc, scl_aoi_cloud_pct, usable, processed, quality_score, tide_level_m, is_demo) "
            "VALUES (?, ?, ?, ?, 1, 1, 80, 1.2, 0)",
            (str(uuid.uuid4()), "SCENE-1", "2026-01-01T00:00:00Z", 5),
        )
        conn.execute(
            "INSERT INTO scene_products (id, scene_id, date_utc, mangrove_area_ha, mean_width_m, quality_score, is_demo) "
            "VALUES (?, ?, ?, ?, ?, ?, 0)",
            (str(uuid.uuid4()), "SCENE-1", "2026-01-01T00:00:00Z", 100, 8, 80),
        )
        conn.commit()
    assert client.get("/api/scenes?usable=true&page=1&page_size=1").status_code == 200
    assert client.get("/api/scenes/SCENE-1").json()["scene_id"] == "SCENE-1"
    assert client.get("/api/scenes/missing").status_code == 404
    payload = client.get("/api/scenes?page=1&page_size=1").json()
    assert payload["total"] == 1 and len(payload["items"]) == 1
    assert payload["data_mode"] == "processed"


def test_alert_writes_require_key_and_read_only(monkeypatch):
    with connection() as conn:
        conn.execute(
            "INSERT INTO alerts (id, site_id, priority, status, confidence, reason_text, evidence, is_demo) "
            "VALUES (?, ?, 'REVIEW', 'needs_review', 70, 'Possible change', '[]', 0)",
            (str(uuid.uuid4()), "A1"),
        )
        conn.commit()
    monkeypatch.setattr("app.config.settings.admin_api_key", "test-key")
    monkeypatch.setattr("app.config.settings.read_only", False)
    alert_id = client.get("/api/alerts").json()["items"][0]["id"]
    assert client.patch(f"/api/alerts/{alert_id}", json={"status": "monitoring"}).status_code == 401
    response = client.patch(
        f"/api/alerts/{alert_id}",
        json={"status": "monitoring"},
        headers={"X-API-Key": "test-key"},
    )
    assert response.status_code == 200
    monkeypatch.setattr("app.config.settings.read_only", True)
    assert client.post(
        f"/api/alerts/{alert_id}/notes",
        json={"text": "reviewed", "author": "tester"},
        headers={"X-API-Key": "test-key"},
    ).status_code == 403


def test_demo_mode_is_not_processed():
    with connection() as conn:
        conn.execute(
            "INSERT INTO scenes (id, scene_id, acquired_at_utc, usable, processed, is_demo) "
            "VALUES (?, 'DEMO', '2026-01-01', 1, 1, 1)",
            (str(uuid.uuid4()),),
        )
        conn.commit()
    assert client.get("/api/scenes").json()["data_mode"] == "demo"
    assert client.get("/api/dashboard").json()["data_mode"] == "demo"


def test_no_old_demo_literals_in_app():
    root = Path(__file__).resolve().parents[1] / "app"
    forbidden = ("184.6", "27 channel segments", "Apr 25, 2026")
    for path in root.rglob("*"):
        if path.suffix not in {".py"}:
            continue
        text = path.read_text(encoding="utf-8")
        for literal in forbidden:
            assert literal not in text
