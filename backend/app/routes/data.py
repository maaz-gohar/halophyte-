import csv
import json
import secrets
import sys
from io import BytesIO, StringIO
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

try:
    from app.config import settings
    from app.db import execute, is_sqlite, query
except ModuleNotFoundError:
    from backend.app.config import settings
    from backend.app.db import execute, is_sqlite, query

router = APIRouter()
ROOT = Path(__file__).resolve().parents[3]


def determine_data_mode(rows):
    if not rows:
        return "empty"
    if all(row.get("is_demo") in (True, 1) for row in rows):
        return "demo"
    return "processed"


def date_key(value):
    if value is None:
        return ""
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else text


def json_value(value):
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return None


def write_authorized(x_api_key: str = Header(None)):
    if settings.read_only:
        raise HTTPException(status_code=403, detail="API is read-only")
    if not settings.admin_api_key or not x_api_key:
        raise HTTPException(status_code=401, detail="X-API-Key required")
    if not secrets.compare_digest(x_api_key, settings.admin_api_key):
        raise HTTPException(status_code=401, detail="Invalid X-API-Key")


@router.get("/api/aoi")
def aoi():
    features = []
    for name in ("aoi.geojson", "study_area.geojson"):
        path = ROOT / "data" / name
        if path.exists():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if payload.get("type") == "FeatureCollection":
                    features.extend(payload.get("features", []))
                elif payload.get("type") == "Feature":
                    features.append(payload)
            except json.JSONDecodeError:
                continue
    return {"type": "FeatureCollection", "features": features}


@router.get("/api/scenes")
def scenes(
    processed: Optional[bool] = None,
    usable: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
):
    sql = "SELECT * FROM scenes"
    conditions, params = [], []
    placeholder = "?" if is_sqlite() else "%s"
    if processed is not None:
        conditions.append(f"processed = {placeholder}")
        params.append(1 if is_sqlite() and processed else (True if processed else False))
    if usable is not None:
        conditions.append(f"usable = {placeholder}")
        params.append(1 if is_sqlite() and usable else (True if usable else False))
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY acquired_at_utc DESC"
    rows = query(sql, tuple(params))
    total = len(rows)
    start = (page - 1) * page_size
    items = []
    for row in rows[start:start + page_size]:
        items.append({
            "scene_id": row["scene_id"],
            "date_utc": row.get("acquired_at_utc"),
            "aoi_cloud_pct": row.get("scl_aoi_cloud_pct"),
            "nodata_pct": row.get("nodata_pct"),
            "tide_level_m": row.get("tide_level_m"),
            "tide_source": row.get("tide_source"),
            "tide_status": row.get("tide_status"),
            "usable": bool(row.get("usable")),
            "processed": bool(row.get("processed")),
            "quality_score": row.get("quality_score"),
        })
    return {"data_mode": determine_data_mode(rows), "items": items, "total": total}


@router.get("/api/scenes/{scene_id}")
def scene_detail(scene_id: str):
    rows = query("SELECT * FROM scenes WHERE scene_id = ? " if is_sqlite() else "SELECT * FROM scenes WHERE scene_id = %s ", (scene_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Scene not found")
    row = rows[0]
    product = query("SELECT * FROM scene_products WHERE scene_id = ? " if is_sqlite() else "SELECT * FROM scene_products WHERE scene_id = %s ", (scene_id,))
    result = {
        "scene_id": row["scene_id"],
        "date_utc": row.get("acquired_at_utc"),
        "aoi_cloud_pct": row.get("scl_aoi_cloud_pct"),
        "nodata_pct": row.get("nodata_pct"),
        "tide_level_m": row.get("tide_level_m"),
        "tide_source": row.get("tide_source"),
        "tide_status": row.get("tide_status"),
        "usable": bool(row.get("usable")),
        "processed": bool(row.get("processed")),
        "quality_score": row.get("quality_score"),
    }
    if product:
        result.update({
            "mangrove_area_ha": product[0].get("mangrove_area_ha"),
            "water_area_ha": product[0].get("water_area_ha"),
            "channel_total_length_m": product[0].get("channel_total_length_m"),
            "mean_width_m": product[0].get("mean_width_m"),
            "connected_components": product[0].get("connected_components"),
            "overlay_urls": json_value(product[0].get("overlay_urls")),
            "bounds": json_value(product[0].get("bounds")),
            "model_version": product[0].get("model_version"),
        })
    return {"data_mode": determine_data_mode([row] + product), **result}


@router.get("/api/map/layers")
def map_layers(date: Optional[str] = None):
    rows = query("SELECT * FROM scene_products ORDER BY date_utc ASC")
    target = date_key(date)
    selected = next(
        (
            r for r in rows
            if target and date_key(r.get("date_utc")) == target
        ),
        rows[-1] if rows and not target else None,
    )
    if not selected:
        return {"data_mode": "empty", "date": date, "bounds": None, "layers": []}
    urls = json_value(selected.get("overlay_urls")) or {}
    bounds_value = json_value(selected.get("bounds"))
    bounds = bounds_value.get("bounds") if isinstance(bounds_value, dict) else bounds_value
    layers = []
    for key, kind, label in (
        ("mangrove", "image", "Mangrove raster"),
        ("mangrove_geojson", "geojson", "Mangrove polygons"),
        ("channels", "geojson", "Tidal channels"),
        ("changes", "geojson", "Detected changes"),
    ):
        url = urls.get(key)
        layers.append({"id": key, "kind": kind, "label": label, "url": url, "available": bool(url)})
    return {"data_mode": determine_data_mode([selected]), "date": selected.get("date_utc"), "bounds": bounds, "layers": layers}


@router.get("/api/changes")
def changes(
    type: Optional[str] = None,
    persistent: Optional[bool] = None,
    from_: Optional[str] = Query(None, alias="from"),
    to: Optional[str] = None,
):
    if is_sqlite():
        rows = query("SELECT * FROM changes")
    else:
        rows = query("SELECT c.*, ST_AsGeoJSON(c.geom)::text AS geom_geojson FROM changes c")
    items = []
    for row in rows:
        if type and row.get("type") != type:
            continue
        if persistent is not None and bool(row.get("persistent")) != persistent:
            continue
        items.append({
            "type": "Feature",
            "geometry": json_value(row.get("geom_geojson") or row.get("geom")),
            "properties": {
                "type": row.get("type"),
                "area_ha": row.get("area_ha"),
                "first_observed": row.get("first_observed"),
                "last_observed": row.get("last_observed"),
                "observations_count": row.get("observations_count"),
                "persistent": bool(row.get("persistent")),
                "confidence": row.get("confidence"),
                "confidence_components": json_value(row.get("confidence_breakdown")),
            },
        })
    result = {"type": "FeatureCollection", "features": items}
    result["data_mode"] = determine_data_mode(rows)
    return result


@router.get("/api/compare")
def compare(from_: str = Query(..., alias="from"), to: str = Query(...)):
    rows = query("SELECT tide_level_m, acquired_at_utc FROM scenes")
    from_key = date_key(from_)
    to_key = date_key(to)
    from_row = next(
        (r for r in rows if from_key and date_key(r.get("acquired_at_utc")) == from_key),
        None,
    )
    to_row = next(
        (r for r in rows if to_key and date_key(r.get("acquired_at_utc")) == to_key),
        None,
    )
    tide_diff = None
    if from_row and to_row and from_row.get("tide_level_m") is not None and to_row.get("tide_level_m") is not None:
        tide_diff = round(float(to_row["tide_level_m"]) - float(from_row["tide_level_m"]), 3)
    changes_rows = query("SELECT * FROM changes")
    fc = changes(from_=from_, to=to)
    compatible = tide_diff is not None and abs(tide_diff) <= 0.5
    if compatible:
        reason_if_not = None
    elif tide_diff is None:
        reason_if_not = "Tide levels are unavailable for one or both selected dates, so area differences cannot be reliably compared."
    else:
        reason_if_not = (
            f"Tide difference is {abs(tide_diff):.2f} m ({float(from_row['tide_level_m']):.2f} m vs "
            f"{float(to_row['tide_level_m']):.2f} m), exceeding the 0.50 m comparability threshold."
        )
    return {
        "data_mode": determine_data_mode(changes_rows),
        "from": from_,
        "to": to,
        "tide_diff_m": tide_diff,
        "compatible": compatible,
        "reason_if_not": reason_if_not,
        "changes": fc,
        "stats": {},
    }


@router.get("/api/alerts")
def alerts(
    priority: Optional[str] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
    from_: Optional[str] = Query(None, alias="from"),
    to: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
):
    rows = query("SELECT * FROM alerts")
    items = []
    for row in rows:
        if priority and row["priority"].upper() != priority.upper():
            continue
        if status and row["status"] != status:
            continue
        if q:
            haystack = f"{row.get('site_id','')} {row.get('reason_text','')}".lower()
            if q.lower() not in haystack:
                continue
        evidence = json_value(row.get("evidence")) or []
        items.append({**row, "evidence": evidence})
    start = (page - 1) * page_size
    return {
        "data_mode": determine_data_mode(rows),
        "items": items[start:start + page_size],
        "total": len(items),
        "page": page,
        "page_size": page_size,
    }


@router.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str):
    rows = query("SELECT * FROM alerts WHERE id = ? " if is_sqlite() else "SELECT * FROM alerts WHERE id = %s ", (alert_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Alert not found")
    row = rows[0]
    notes = query("SELECT * FROM alert_notes WHERE alert_id = ? " if is_sqlite() else "SELECT * FROM alert_notes WHERE alert_id = %s ", (alert_id,))
    return {
        **row,
        "data_mode": determine_data_mode([row]),
        "evidence": json_value(row.get("evidence")) or [],
        "timeline": [],
        "confidence_breakdown": {},
        "notes": notes,
    }


@router.patch("/api/alerts/{alert_id}")
def alert_patch(alert_id: str, body: dict, x_api_key: str = Header(None)):
    write_authorized(x_api_key)
    status = body.get("status")
    if status not in {"needs_review", "confirmed", "dismissed", "monitoring"}:
        raise HTTPException(status_code=422, detail="Invalid status")
    execute("UPDATE alerts SET status = ? WHERE id = ? " if is_sqlite() else "UPDATE alerts SET status = %s WHERE id = %s ", (status, alert_id))
    return alert_detail(alert_id)


@router.post("/api/alerts/{alert_id}/notes")
def alert_note(alert_id: str, body: dict, x_api_key: str = Header(None)):
    write_authorized(x_api_key)
    text = str(body.get("text", "")).strip()
    if not text:
        raise HTTPException(status_code=422, detail="text is required")
    note_id = str(uuid4())
    execute(
        "INSERT INTO alert_notes (id, alert_id, author, note) VALUES (?, ?, ?, ?)" if is_sqlite()
        else "INSERT INTO alert_notes (id, alert_id, author, note) VALUES (%s, %s, %s, %s)",
        (note_id, alert_id, str(body.get("author", "unknown")), text),
    )
    return {"id": note_id, "alert_id": alert_id, "author": body.get("author", "unknown"), "text": text}


@router.get("/api/export")
def export(
    what: str = Query("scenes", pattern="^(scenes|alerts|changes)$"),
    format: str = Query("csv", pattern="^(csv|geojson)$"),
):
    if what == "scenes":
        rows = query("SELECT * FROM scenes")
    elif what == "alerts":
        rows = query("SELECT * FROM alerts")
    else:
        rows = query("SELECT * FROM changes")
    if format == "geojson":
        features = [{"type": "Feature", "geometry": None, "properties": r} for r in rows]
        payload = {"type": "FeatureCollection", "features": features}
        return JSONResponse(payload, headers={"Content-Disposition": f'attachment; filename="halophyte-{what}.geojson"'})
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=sorted({key for row in rows for key in row.keys()}))
    if rows:
        writer.writeheader()
        writer.writerows(rows)
    else:
        writer.writeheader()
    return PlainTextResponse(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="halophyte-{what}.csv"'})


@router.get("/api/export/report.pdf")
def report_pdf(alert_id: str):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except Exception:
        raise HTTPException(status_code=503, detail="PDF support is unavailable")
    rows = query("SELECT * FROM alerts WHERE id = ? " if is_sqlite() else "SELECT * FROM alerts WHERE id = %s ", (alert_id,))
    alert = rows[0] if rows else None
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    pdf.drawString(72, 720, "Halophyte alert report")
    pdf.drawString(72, 690, f"Alert ID: {alert_id}")
    if alert:
        pdf.drawString(72, 660, f"Priority: {alert.get('priority')}")
        pdf.drawString(72, 630, f"Status: {alert.get('status')}")
        pdf.drawString(72, 600, f"Confidence: {alert.get('confidence')}")
        pdf.drawString(72, 570, f"Possible evidence: {str(json_value(alert.get('evidence')) or [])[:300]}")
    else:
        pdf.drawString(72, 660, "Alert not found")
    pdf.drawString(72, 540, "Limitations: verification of satellite, tide, and field conditions is required.")
    pdf.save()
    output.seek(0)
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="alert-{alert_id}.pdf"'})


@router.get("/api/evaluation")
def evaluation():
    result = {}
    root = ROOT / "docs" / "results"
    mapping = {"mapping_results.json": "mapping_results", "tide_validation.json": "tide_validation", "changes_eval.json": "changes_eval"}
    for filename, key in mapping.items():
        path = root / filename
        if not path.exists():
            result[key] = {"available": False, "generated_at": None, "data": None}
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        result[key] = {
            "available": True,
            "generated_at": payload.get("generated_at") or payload.get("timestamp"),
            "data": payload,
        }
    return result


@router.post("/api/experimental/analysis")
async def experimental_analysis(
    baseline: Optional[UploadFile] = File(None),
    current: Optional[UploadFile] = File(None),
    baseline_date: str = Form("2025-01-20"),
    current_date: str = Form("2025-12-08"),
    minimum_change_ha: float = Form(0.1),
):
    max_bytes = settings.max_upload_mb * 1024 * 1024
    for upload in (baseline, current):
        if upload is not None:
            if not upload.filename or Path(upload.filename).suffix.lower() not in {".tif", ".tiff"}:
                raise HTTPException(status_code=400, detail="Only GeoTIFF .tif or .tiff files are supported")
            content = await upload.read(max_bytes + 1)
            if len(content) > max_bytes:
                raise HTTPException(status_code=413, detail="Uploaded file exceeds MAX_UPLOAD_MB")
            await upload.seek(0)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        from archive.legacy_backend_main import create_analysis
    except ModuleNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Experimental analysis module is not available on this server.",
        )
    return await create_analysis(
        baseline=baseline,
        current=current,
        baseline_date=baseline_date,
        current_date=current_date,
        minimum_change_ha=minimum_change_ha,
    )
