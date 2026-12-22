from fastapi import APIRouter, Query
from pathlib import Path
import json

try:
    from app.db import query
except ModuleNotFoundError:
    from backend.app.db import query

router = APIRouter()
ROOT = Path(__file__).resolve().parents[3]


def determine_data_mode(rows):
    if not rows:
        return "empty"
    if all(row.get("is_demo") in (True, 1) for row in rows):
        return "demo"
    return "processed"


@router.get("/api/health")
def health():
    try:
        run = query("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1")
        db_connected = True
    except Exception:
        run = []
        db_connected = False
    rows = query("SELECT is_demo FROM scenes") if db_connected else []
    postgis = False
    if db_connected:
        try:
            query("SELECT PostGIS_Version()")
            postgis = True
        except Exception:
            postgis = False
    last = run[0] if run else None
    return {
        "status": "ok",
        "data_mode": determine_data_mode(rows),
        "db": {"connected": db_connected, "postgis": postgis},
        "last_pipeline_run": last,
        "version": "0.2.0",
    }


@router.get("/api/dashboard")
def dashboard(from_: str = Query(None, alias="from"), to: str = Query(None)):
    scene_db_rows = query("SELECT is_demo FROM scenes")
    scene_rows = query(
        "SELECT sp.*, s.acquired_at_utc, s.usable, s.quality_score, s.tide_level_m, s.is_demo "
        "FROM scene_products sp LEFT JOIN scenes s ON s.scene_id=sp.scene_id "
        "ORDER BY sp.date_utc"
    )
    alert_rows = query("SELECT * FROM alerts")
    high = sum(r["priority"] == "HIGH" for r in alert_rows)
    review = sum(r["priority"] == "REVIEW" for r in alert_rows)
    low = sum(r["priority"] == "LOW" for r in alert_rows)
    needs_review = sum(r["status"] == "needs_review" for r in alert_rows)
    latest = scene_rows[-1] if scene_rows else None
    trend = [
        {
            "date": r.get("date_utc") or r.get("acquired_at_utc"),
            "mangrove_area_ha": r.get("mangrove_area_ha"),
            "quality_score": r.get("quality_score"),
            "tide_level_m": r.get("tide_level_m"),
            "usable": bool(r.get("usable", 1)),
        }
        for r in scene_rows
    ]
    comparison_pairs = []
    for earlier in trend:
        for later in trend:
            if earlier["date"] == later["date"]:
                continue
            earlier_tide = earlier.get("tide_level_m")
            later_tide = later.get("tide_level_m")
            tide_diff = (
                abs(float(later_tide) - float(earlier_tide))
                if earlier_tide is not None and later_tide is not None
                else None
            )
            comparison_pairs.append({
                "from": earlier["date"],
                "to": later["date"],
                "tide_diff_m": round(tide_diff, 6) if tide_diff is not None else None,
                "compatible": bool(tide_diff is not None and tide_diff <= 0.5),
                "reason_if_not": (
                    None if tide_diff is not None and tide_diff <= 0.5
                    else "Tide difference exceeds 0.5 m." if tide_diff is not None
                    else "Tide levels are unavailable."
                ),
            })
    mode = determine_data_mode(scene_db_rows + scene_rows + alert_rows)
    if not scene_rows:
        limitations = ["No processed scene products are available."]
    else:
        limitations = []
        if len(trend) >= 2 and not any(pair["compatible"] for pair in comparison_pairs):
            limitations.append(
                "No current scene pair is tide-compatible (all pairs differ by more than 0.5 m), so area differences are not reported as verified change."
            )
        if latest.get("mean_width_m") is None:
            limitations.append(
                "Tidal-channel measurements are provisional until a reference channel skeleton is available."
            )
        limitations.append(
            "Tide heights are harmonic astronomical predictions, and satellite classifications require field verification."
        )
    return {
        "data_mode": mode,
        "as_of": latest.get("date_utc") if latest else None,
        "mangrove": {
            "area_ha": latest.get("mangrove_area_ha") if latest else None,
            "delta_ha": None,
            "delta_days": None,
            "quality": latest.get("quality_score") if latest else None,
        },
        "channels": {
            "reference_segments": None,
            "mean_width_m": latest.get("mean_width_m") if latest else None,
            "disconnected_segments": None,
        },
        "alerts": {"high": high, "review": review, "low": low, "needs_review": needs_review},
        "trend": trend,
        "comparison_pairs": comparison_pairs,
        "limitations": limitations,
    }
