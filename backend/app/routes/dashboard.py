from fastapi import APIRouter, HTTPException

try:
    from app.config import settings
except ModuleNotFoundError:
    from backend.app.config import settings

router = APIRouter()

DASHBOARD = {
    "metrics": {
        "mangroveCover": {"value": "184.6", "change": "No verified baseline comparison"},
        "channelSegments": {"value": "27", "change": "Visible segments in sample"},
        "needsReview": {"value": "2", "change": "Illustrative flags only"},
        "latestImage": {
            "quality": "Usable sample",
            "date": "Apr 25, 2026",
            "note": "cloud-free demo",
            "score": 82,
        },
    },
    "trend": {
        "labels": ["Jan 15", "Feb 01", "Feb 20", "Mar 08", "Mar 25", "Apr 10", "Apr 25"],
        "values": [185.3, 185.1, 185.0, 184.9, 184.8, 184.7, 184.6],
    },
    "comparison": {
        "mangrove": "Sample estimate",
        "channels": "Visible in sample",
        "flags": "2 illustrative",
    },
    "alerts": [
        {
            "id": "alert-01",
            "location": "Korangi Creek · East bank",
            "coordinates": "24.7821° N, 67.1864° E",
            "observation": "Possible channel narrowing",
            "evidence": "Persistent in sample comparison",
            "firstObserved": "Feb 20, 2026",
            "nearbyChange": "Apr 25, 2026",
            "priority": "Review",
            "status": "Needs review",
            "confidence": 68,
            "description": "A visible channel feature differs between illustrative dates. Tide conditions and image detail have not been independently verified.",
        },
        {
            "id": "alert-02",
            "location": "Korangi Creek · South inlet",
            "coordinates": "24.7498° N, 67.2012° E",
            "observation": "Possible vegetation change",
            "evidence": "Single-date sample flag",
            "firstObserved": "Apr 10, 2026",
            "nearbyChange": "Not confirmed",
            "priority": "Low",
            "status": "Unconfirmed",
            "confidence": 54,
            "description": "A small vegetation difference appears in the sample layer. Additional usable images or on-site evidence would be needed to assess it.",
        },
    ],
}


@router.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "halophyte-api",
        "data_mode": settings.data_mode,
        "database": "sqlite-fallback" if settings.database_url.startswith("sqlite") else "configured",
        "last_pipeline_run": None,
    }


@router.get("/api/dashboard")
def dashboard():
    return {**DASHBOARD, "data_mode": settings.data_mode}


@router.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str):
    for alert in DASHBOARD["alerts"]:
        if alert["id"] == alert_id:
            return alert
    raise HTTPException(status_code=404, detail="Alert not found")
