from pathlib import Path

import numpy as np
import rasterio
import time
from rasterio.mask import mask
from rasterio.warp import transform_geom
from shapely.geometry import shape


CLOUD_SCL_CLASSES = frozenset((8, 9, 10))


def scene_intersects_aoi(item, geometry: dict) -> bool:
    if not item.geometry:
        return False
    return shape(geometry).intersects(shape(item.geometry))


def compute_scl_aoi_cloud_pct(item, geometry: dict) -> float | None:
    if "SCL" not in item.assets:
        return None

    last_error = None
    source = None
    for attempt in range(3):
        try:
            source = rasterio.open(item.assets["SCL"].href)
            break
        except Exception as error:
            last_error = error
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    if source is None:
        raise RuntimeError(
            f"Unable to open SCL asset for {getattr(item, 'id', 'unknown scene')}"
        ) from last_error

    with source:
        try:
            source_geometry = transform_geom(
                "EPSG:4326",
                source.crs,
                geometry,
            )
        except Exception:
            return None
        clipped, _ = mask(
            source,
            [source_geometry],
            crop=True,
            all_touched=False,
            filled=True,
            nodata=0,
        )
        scl = clipped[0]

    valid = (scl != 0)
    if not np.any(valid):
        return None
    cloud = np.isin(scl[valid], tuple(CLOUD_SCL_CLASSES))
    return round(float(np.count_nonzero(cloud) * 100.0 / cloud.size), 6)


def normalize_s2_reflectance(
    raw: np.ndarray,
    asset,
    item,
    fallback_scale: float = 0.0001,
) -> tuple[np.ndarray, dict]:
    bands = (asset.extra_fields or {}).get("raster:bands") or []
    band_metadata = bands[0] if bands else {}
    scale = float(band_metadata.get("scale", fallback_scale))
    offset = float(band_metadata.get("offset", 0.0))

    baseline = str(
        getattr(item, "properties", {}).get("s2:processing_baseline", "")
    )
    if not bands and baseline:
        try:
            baseline_number = float(baseline)
        except ValueError:
            baseline_number = 0.0
        if baseline_number >= 4.0:
            offset = -0.1

    normalized = raw.astype(np.float32) * scale + offset
    normalized = np.where(raw == 0, np.nan, normalized)
    metadata = {
        "reflectance_normalized": "true",
        "reflectance_scale": str(scale),
        "reflectance_offset": str(offset),
        "processing_baseline": baseline,
    }
    return normalized, metadata
