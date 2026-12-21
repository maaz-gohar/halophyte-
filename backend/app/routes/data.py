import csv
import json
from io import StringIO
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse, StreamingResponse

try:
    from app.config import settings
except ModuleNotFoundError:
    from backend.app.config import settings

router = APIRouter()

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = ROOT / "data" / "scene_inventory.json"
TIDES = ROOT / "data" / "scene_tides.csv"
CHANGE_REPORT = ROOT / "docs" / "results" / "change_priority_demo.json"


def inventory_payload():
    if not INVENTORY.exists():
        return {"status": "demo", "scenes": []}
    return json.loads(INVENTORY.read_text(encoding="utf-8"))


@router.get("/api/scenes")
def scenes(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
):
    payload = inventory_payload()
    scenes = payload.get("scenes", [])
    start = (page - 1) * page_size
    return {
        "data_mode": "demo" if payload.get("status") != "real" else "processed",
        "page": page,
        "page_size": page_size,
        "total": len(scenes),
        "items": scenes[start:start + page_size],
    }


@router.get("/api/scenes/{scene_id}")
def scene_detail(scene_id: str):
    scene = next(
        (item for item in inventory_payload().get("scenes", [])
         if item.get("scene_id") == scene_id),
        None,
    )
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene


@router.get("/api/changes")
def changes():
    if not CHANGE_REPORT.exists():
        return {"data_mode": "demo", "items": []}
    payload = json.loads(CHANGE_REPORT.read_text(encoding="utf-8"))
    return {
        "data_mode": payload.get("data_mode", "demo"),
        "items": payload.get("changes", []),
    }


@router.get("/api/compare")
def compare(from_: str = Query(None, alias="from"), to: str = Query(None)):
    payload = json.loads(CHANGE_REPORT.read_text(encoding="utf-8")) if CHANGE_REPORT.exists() else {
        "changes": [],
        "data_mode": "demo",
    }
    return {
        "data_mode": payload.get("data_mode", "demo"),
        "from": from_,
        "to": to,
        "changes": payload.get("changes", []),
        "features": {"type": "FeatureCollection", "features": []},
        "note": "No real before/after polygons exist yet.",
    }


@router.get("/api/map/layers")
def map_layers(date: str = Query(None)):
    return {
        "data_mode": "demo",
        "date": date,
        "aoi": {
            "type": "FeatureCollection",
            "features": [],
        },
        "layers": {
            "mangrove": None,
            "channel": None,
            "changes": None,
        },
        "note": "Processed raster/vector layers are not available yet.",
    }


@router.get("/api/alerts")
def alerts(page: int = Query(1, ge=1), page_size: int = Query(100, ge=1, le=1000)):
    payload = json.loads(CHANGE_REPORT.read_text(encoding="utf-8")) if CHANGE_REPORT.exists() else {"alerts": []}
    items = payload.get("alerts", [])
    start = (page - 1) * page_size
    return {
        "data_mode": payload.get("data_mode", "demo"),
        "page": page,
        "page_size": page_size,
        "total": len(items),
        "items": items[start:start + page_size],
    }


@router.get("/api/export")
def export(format: str = Query("geojson", pattern="^(geojson|csv)$")):
    payload = inventory_payload()
    scenes = payload.get("scenes", [])
    if format == "csv":
        output = StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["scene_id", "acquired_at_utc", "tile_cloud_pct", "usable", "tide_level_m", "tide_source"],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(scenes)
        return PlainTextResponse(
            output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="halophyte-scenes.csv"'},
        )
    geojson = {
        "type": "FeatureCollection",
        "features": [],
    }
    return geojson
