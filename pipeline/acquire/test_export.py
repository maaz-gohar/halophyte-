import argparse
import json
import math
from datetime import date
from pathlib import Path

import numpy as np
import planetary_computer
import rasterio
from PIL import Image
from pystac_client import Client
from rasterio.transform import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds
from shapely.geometry import shape
from pipeline.acquire.cloud import compute_scl_aoi_cloud_pct, normalize_s2_reflectance


PLANETARY_COMPUTER_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
BANDS = (
    ("B2", "B02"),
    ("B3", "B03"),
    ("B4", "B04"),
    ("B8", "B08"),
    ("B11", "B11"),
    ("B12", "B12"),
    ("SCL", "SCL"),
)


def load_aoi_geometry(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("type") != "FeatureCollection":
        raise ValueError("AOI must be a GeoJSON FeatureCollection")
    features = payload.get("features", [])
    if not features:
        raise ValueError("AOI has no features")
    if len(features) == 1:
        return features[0]["geometry"]
    geometries = [shape(feature["geometry"]) for feature in features]
    from shapely.ops import unary_union
    return unary_union(geometries).__geo_interface__


def find_test_scene(start: str, end: str, geometry: dict, cloud_limit: float):
    catalog = Client.open(PLANETARY_COMPUTER_URL)
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        intersects=geometry,
        datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": cloud_limit}},
        sortby=[{"field": "eo:cloud_cover", "direction": "asc"}],
        max_items=100,
    )
    items = []
    for item in search.items():
        if all(asset in item.assets for _, asset in BANDS):
            items.append(item)
    if not items:
        raise RuntimeError("No usable scene has all required bands")
    return min(items, key=lambda item: item.properties.get("eo:cloud_cover", 100.0))


def reproject_asset(asset_href: str, dst_crs, dst_transform, width: int,
                    height: int, nearest: bool = False) -> np.ndarray:
    destination = np.zeros((height, width), dtype=np.uint16)
    with rasterio.open(asset_href) as source:
        reproject(
            source=rasterio.band(source, 1),
            destination=destination,
            src_transform=source.transform,
            src_crs=source.crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            src_nodata=source.nodata,
            dst_nodata=0,
            resampling=Resampling.nearest if nearest else Resampling.bilinear,
        )
    return destination


def stretch_rgb(rgb: np.ndarray) -> np.ndarray:
    stretched = np.zeros_like(rgb, dtype=np.uint8)
    for index in range(3):
        band = rgb[:, :, index].astype(np.float32)
        valid = np.isfinite(band) & (band > 0)
        if not np.any(valid):
            continue
        lower, upper = np.percentile(band[valid], (2.0, 98.0))
        if upper <= lower:
            upper = lower + 1.0
        scaled = np.clip((band - lower) * 255.0 / (upper - lower), 0, 255)
        stretched[:, :, index][valid] = np.nan_to_num(
            scaled[valid],
            nan=0.0,
            posinf=255.0,
            neginf=0.0,
        ).astype(np.uint8)
    return stretched


def main() -> None:
    parser = argparse.ArgumentParser(description="Export one Planetary Computer test GeoTIFF")
    parser.add_argument("--aoi", type=Path, default=Path("data/aoi.geojson"))
    parser.add_argument("--start", default="2025-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--cloud-limit", type=float, default=30.0)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/test_2025"))
    args = parser.parse_args()

    geometry = load_aoi_geometry(args.aoi)
    item = find_test_scene(args.start, args.end, geometry, args.cloud_limit)
    item = planetary_computer.sign(item)

    missing = [asset_name for _, asset_name in BANDS if asset_name not in item.assets]
    if missing:
        raise RuntimeError(f"Selected scene is missing assets: {missing}")

    bounds = shape(geometry).bounds
    with rasterio.open(item.assets["B02"].href) as probe:
        source_crs = probe.crs
    aoi_bounds = transform_bounds("EPSG:4326", source_crs, *bounds, densify_pts=21)

    width = int(math.ceil((aoi_bounds[2] - aoi_bounds[0]) / 10.0))
    height = int(math.ceil((aoi_bounds[3] - aoi_bounds[1]) / 10.0))
    dst_transform = from_bounds(
        aoi_bounds[0],
        aoi_bounds[1],
        aoi_bounds[2],
        aoi_bounds[3],
        width,
        height,
    )
    if width <= 0 or height <= 0:
        raise RuntimeError("AOI produced an invalid raster extent")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    tif_path = args.output_dir / f"{item.id}_test_7band.tif"
    preview_path = args.output_dir / f"{item.id}_preview.png"
    report_path = args.output_dir / f"{item.id}_test_report.json"

    arrays = []
    for display_name, asset_name in BANDS:
        array = reproject_asset(
            item.assets[asset_name].href,
            source_crs,
            dst_transform,
            width,
            height,
            nearest=(asset_name in ("B11", "B12", "SCL")),
        )
        if display_name != "SCL":
            array, _ = normalize_s2_reflectance(
                array,
                item.assets[asset_name],
                item,
            )
        arrays.append(array)

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": len(BANDS),
        "dtype": "float32",
        "crs": source_crs,
        "transform": dst_transform,
        "nodata": np.nan,
        "compress": "deflate",
        "predictor": 3,
    }
    with rasterio.open(tif_path, "w", **profile) as destination:
        for index, (display_name, _) in enumerate(BANDS, start=1):
            destination.write(arrays[index - 1], index)
            destination.set_band_description(index, display_name)
        destination.update_tags(
            provider="Planetary Computer",
            data_status="real",
            source_scene=item.id,
            band_order="B2,B3,B4,B8,B11,B12,SCL",
            reflectance_normalized="true",
            reflectance_units="surface_reflectance",
        )

    red = arrays[2]
    green = arrays[1]
    blue = arrays[0]
    rgb = np.dstack((red, green, blue))
    Image.fromarray(stretch_rgb(rgb), mode="RGB").save(preview_path)

    report = {
        "status": "real",
        "provider": "planetary-computer",
        "scene_id": item.id,
        "acquired_at_utc": item.properties.get("datetime"),
        "tile_cloud_pct": item.properties.get("eo:cloud_cover"),
        "cloud_pct_source": "eo:cloud_cover",
        "scl_aoi_cloud_pct": compute_scl_aoi_cloud_pct(item, geometry),
        "date_range": [args.start, args.end],
        "tif": str(tif_path),
        "preview": str(preview_path),
        "band_order": [display_name for display_name, _ in BANDS],
        "band_descriptions": [display_name for display_name, _ in BANDS],
        "crs": source_crs.to_string(),
        "width": width,
        "height": height,
        "dtype": "float32",
        "size_bytes": tif_path.stat().st_size,
        "nodata": "NaN",
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Scene: {item.id}")
    print(f"Acquired: {item.properties.get('datetime')}")
    print(f"Tile eo:cloud_cover %: {item.properties.get('eo:cloud_cover')}")
    print(f"Band order: {report['band_order']}")
    print(f"CRS: {report['crs']}")
    print(f"Size: {width} x {height}")
    print(f"GeoTIFF: {tif_path} ({tif_path.stat().st_size:,} bytes)")
    print(f"Preview: {preview_path}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
