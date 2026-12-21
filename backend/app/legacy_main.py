from datetime import date
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional
from uuid import uuid4

import numpy as np
import rasterio
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from rasterio.enums import Resampling
from rasterio.features import shapes
from rasterio.transform import Affine
from rasterio.warp import reproject
from scipy import ndimage
from pyproj import CRS, Transformer


app = FastAPI(
    title="Halophyte API",
    description="Local API for the Korangi Creek monitoring pilot.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASELINE_GEOTIFF = ROOT / "data" / "raw" / "baseline_2025"
DEFAULT_CURRENT_GEOTIFF = ROOT / "data" / "raw" / "current_2025"


def default_geotiff(directory: Path) -> Path:
    candidates = sorted(directory.glob("*_test_7band.tif"))
    if not candidates:
        candidates = sorted(ROOT.glob("data/raw/**/*_test_7band.tif"))
    if not candidates:
        candidates = sorted(ROOT.glob("data/raw/**/*_7band.tif"))
    if not candidates:
        fallback = ROOT / "data" / "raw" / "test_2025"
        candidates = sorted(fallback.glob("*_test_7band.tif"))
    if not candidates:
        raise HTTPException(
            status_code=409,
            detail=f"No generated GeoTIFF found in {directory}",
        )
    return candidates[-1]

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
            "description": (
                "A visible channel feature differs between the illustrative dates. "
                "Tide conditions and image detail have not been independently verified."
            ),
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
            "description": (
                "A small vegetation difference appears in the sample layer. Additional "
                "usable images or on-site evidence would be needed to assess it."
            ),
        },
    ],
}


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "halophyte-api", "data_mode": "illustrative"}


@app.get("/api/dashboard")
def dashboard():
    return DASHBOARD


@app.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str):
    for alert in DASHBOARD["alerts"]:
        if alert["id"] == alert_id:
            return alert
    raise HTTPException(status_code=404, detail="Alert not found")


ANALYSES = {}


def save_upload(upload: UploadFile) -> tuple[Path, str]:
    if not upload.filename:
        raise HTTPException(status_code=400, detail="A GeoTIFF filename is required")
    if not upload.filename.lower().endswith((".tif", ".tiff")):
        raise HTTPException(status_code=400, detail="Only GeoTIFF (.tif or .tiff) files are supported")

    suffix = Path(upload.filename).suffix.lower()
    with NamedTemporaryFile(delete=False, suffix=suffix) as temporary:
        while chunk := upload.file.read(1024 * 1024):
            temporary.write(chunk)
        return Path(temporary.name), upload.filename


def classify_mangrove(dataset: rasterio.io.DatasetReader) -> tuple[np.ndarray, np.ndarray]:
    bands = dataset.read(
        out_dtype="float32",
        resampling=Resampling.bilinear,
    )
    valid = np.ones(bands.shape[1:], dtype=bool)
    for band in bands:
        valid &= np.isfinite(band) & (band > 0)

    descriptions = [description or "" for description in dataset.descriptions]
    band_index = {
        description.upper(): index
        for index, description in enumerate(descriptions)
    }

    if {"B4", "B8"}.issubset(band_index):
        red = bands[band_index["B4"]]
        nir = bands[band_index["B8"]]
        denominator = nir + red
        ndvi = np.divide(nir - red, denominator, out=np.zeros_like(nir), where=denominator != 0)
        mangrove = valid & (ndvi > 0.18) & (ndvi < 0.95)
    elif bands.shape[0] >= 3:
        red, green, blue = bands[0], bands[1], bands[2]
        denominator = green + red
        ndvi = np.divide(green - red, denominator, out=np.zeros_like(green), where=denominator != 0)
        red_sum = red + green + blue
        green_fraction = np.divide(green, red_sum, out=np.zeros_like(green), where=red_sum != 0)
        mangrove = valid & (ndvi > 0.03) & (green_fraction > 0.36)
    else:
        band = bands[0]
        low = np.percentile(band[valid], 10) if valid.any() else 0
        high = np.percentile(band[valid], 90) if valid.any() else 1
        normalized = np.clip((band - low) / max(high - low, 1e-6), 0, 1)
        mangrove = valid & (normalized > 0.55)

    mangrove = ndimage.binary_opening(mangrove, structure=np.ones((3, 3)))
    mangrove = ndimage.binary_closing(mangrove, structure=np.ones((3, 3)))
    labeled, component_count = ndimage.label(mangrove)
    if component_count:
        component_sizes = np.bincount(labeled.ravel())
        mangrove = np.isin(labeled, np.flatnonzero(component_sizes >= 9))
    return mangrove.astype(np.uint8), valid.astype(np.uint8)


def geometry_area_hectares(geometry: dict, source_crs: CRS) -> float:
    lon_lat_crs = CRS.from_epsg(4326)
    lon_lat_geometry = rasterio.warp.transform_geom(source_crs, lon_lat_crs, geometry)
    ring = lon_lat_geometry["coordinates"][0]
    xs = [point[0] for point in ring]
    ys = [point[1] for point in ring]
    from pyproj import Geod
    geod = Geod(ellps="WGS84")
    area, _ = geod.polygon_area_perimeter(xs, ys)
    return abs(area) / 10000


def polygon_changes(
    change_mask: np.ndarray,
    transform: Affine,
    source_crs: CRS,
    change_type: str,
    minimum_area_ha: float,
) -> tuple[list[dict], float]:
    features = []
    total_area = 0.0

    for geometry, value in shapes(change_mask.astype(np.uint8), mask=change_mask.astype(np.uint8), transform=transform):
        if int(value) != 1:
            continue
        area_ha = geometry_area_hectares(geometry, source_crs)
        if area_ha < minimum_area_ha:
            continue
        lon_lat_geometry = rasterio.warp.transform_geom(source_crs, CRS.from_epsg(4326), geometry)
        properties = {
            "change_type": change_type,
            "area_ha": round(area_ha, 4),
            "confidence": 72,
            "review_status": "pending",
        }
        features.append({"type": "Feature", "geometry": lon_lat_geometry, "properties": properties})
        total_area += area_ha

    return features, total_area


@app.post("/api/analysis")
async def create_analysis(
    baseline: Optional[UploadFile] = None,
    current: Optional[UploadFile] = None,
    baseline_date: str = Form("2025-01-20"),
    current_date: str = Form("2025-12-08"),
    minimum_change_ha: float = Form(0.1),
):
    if minimum_change_ha <= 0:
        raise HTTPException(status_code=400, detail="minimum_change_ha must be greater than zero")
    try:
        baseline_date_value = date.fromisoformat(baseline_date)
        current_date_value = date.fromisoformat(current_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Dates must use YYYY-MM-DD format")
    if baseline_date_value >= current_date_value:
        raise HTTPException(status_code=400, detail="baseline_date must be earlier than current_date")

    if baseline is not None:
        baseline_path, baseline_name = save_upload(baseline)
    else:
        baseline_path = default_geotiff(DEFAULT_BASELINE_GEOTIFF)
        baseline_name = baseline_path.name
    if current is not None:
        current_path, current_name = save_upload(current)
    else:
        current_path = default_geotiff(DEFAULT_CURRENT_GEOTIFF)
        current_name = current_path.name

    try:
        with rasterio.open(baseline_path) as baseline_dataset:
            baseline_mask, baseline_valid = classify_mangrove(baseline_dataset)
            transform = baseline_dataset.transform
            crs = baseline_dataset.crs or CRS.from_epsg(4326)

            with rasterio.open(current_path) as current_dataset:
                current_mask = np.zeros(
                    (baseline_dataset.height, baseline_dataset.width),
                    dtype=np.uint8,
                )
                classified_current, current_valid = classify_mangrove(current_dataset)
                reproject(
                    classified_current,
                    current_mask,
                    src_transform=current_dataset.transform,
                    src_crs=current_dataset.crs or CRS.from_epsg(4326),
                    dst_transform=transform,
                    dst_crs=crs,
                    resampling=Resampling.nearest,
                )

        loss_mask = (baseline_mask == 1) & (current_mask == 0) & (baseline_valid == 1)
        gain_mask = (baseline_mask == 0) & (current_mask == 1) & (current_valid == 1)

        losses, loss_area = polygon_changes(
            loss_mask,
            transform,
            crs,
            "possible_mangrove_loss",
            minimum_change_ha,
        )
        gains, gain_area = polygon_changes(
            gain_mask,
            transform,
            crs,
            "possible_mangrove_gain",
            minimum_change_ha,
        )
        features = losses + gains

        alerts = []
        for index, feature in enumerate(features, start=1):
            properties = feature["properties"]
            change_type = properties["change_type"]
            lon_lat = feature["geometry"]["coordinates"][0][0]
            alerts.append({
                "id": f"change-{index:03d}",
                "location": "Korangi Creek · detected polygon",
                "coordinates": f"{lon_lat[1]:.5f}° N, {lon_lat[0]:.5f}° E",
                "observation": (
                    "Possible mangrove loss"
                    if change_type == "possible_mangrove_loss"
                    else "Possible mangrove gain"
                ),
                "evidence": f"Changed area: {properties['area_ha']} ha",
                "firstObserved": baseline_date,
                "nearbyChange": current_date,
                "priority": "Review",
                "status": "Needs review",
                "confidence": properties["confidence"],
                "description": (
                    "An experimental vegetation classifier detected a possible change between "
                    "the uploaded rasters. Clouds, tide state, resolution, and crop alignment "
                    "must be reviewed before this is treated as a verified finding."
                ),
                "area_ha": properties["area_ha"],
                "geometry": feature["geometry"],
            })

        analysis_id = str(uuid4())
        geojson = {
            "type": "FeatureCollection",
            "features": features,
            "properties": {
                "analysis_id": analysis_id,
                "data_mode": "experimental_local",
                "baseline_filename": baseline_name,
                "current_filename": current_name,
                "baseline_date": baseline_date,
                "current_date": current_date,
                "method": "NDVI/green-vegetation heuristic",
                "loss_area_ha": round(loss_area, 4),
                "gain_area_ha": round(gain_area, 4),
                "minimum_change_ha": minimum_change_ha,
            },
        }
        ANALYSES[analysis_id] = geojson
        return {
            "analysis_id": analysis_id,
            "status": "completed",
            "data_mode": "experimental_local",
            "feature_count": len(features),
            "loss_area_ha": round(loss_area, 4),
            "gain_area_ha": round(gain_area, 4),
            "geojson": geojson,
            "alerts": alerts,
        }
    except rasterio.errors.RasterioError as error:
        raise HTTPException(status_code=400, detail=f"Could not read a GeoTIFF: {error}")
    finally:
        baseline_path.unlink(missing_ok=True)
        current_path.unlink(missing_ok=True)


@app.get("/api/analysis/{analysis_id}/geojson")
def analysis_geojson(analysis_id: str):
    analysis = ANALYSES.get(analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analysis
