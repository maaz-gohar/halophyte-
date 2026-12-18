import argparse
import json
import math
import shutil
from datetime import date
from pathlib import Path

import numpy as np
import planetary_computer
import rasterio
from pystac_client import Client
from rasterio.transform import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds
from shapely.geometry import shape
from shapely.ops import unary_union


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


def load_aoi(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("type") != "FeatureCollection":
        raise ValueError("AOI must be a GeoJSON FeatureCollection")
    geometries = [shape(feature["geometry"]) for feature in payload.get("features", [])]
    if not geometries:
        raise ValueError("AOI has no features")
    if len(geometries) == 1:
        return geometries[0].__geo_interface__
    return unary_union(geometries).__geo_interface__


def find_scenes(start: str, end: str, geometry: dict, cloud_limit: float):
    catalog = Client.open(PLANETARY_COMPUTER_URL)
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        intersects=geometry,
        datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": 100}},
        sortby=[{"field": "datetime", "direction": "asc"}],
    )
    scenes = []
    aoi = shape(geometry)
    for item in search.items():
        cloud = item.properties.get("eo:cloud_cover")
        if cloud is not None and float(cloud) <= cloud_limit:
            item_geometry = shape(item.geometry) if item.geometry else None
            if item_geometry is None or not aoi.intersects(item_geometry):
                continue
            if all(asset in item.assets for _, asset in BANDS):
                scenes.append(item)
    return scenes


def profile_source_nodata_ratio(array: np.ndarray) -> float:
    if array.size == 0:
        return 1.0
    return float(np.count_nonzero(array == 0) / array.size)


def export_scene(item, geometry: dict, output_dir: Path) -> dict:
    item = planetary_computer.sign(item)
    bounds = shape(geometry).bounds
    with rasterio.open(item.assets["B02"].href) as probe:
        crs = probe.crs

    transformed_bounds = transform_bounds("EPSG:4326", crs, *bounds, densify_pts=21)
    width = int(math.ceil((transformed_bounds[2] - transformed_bounds[0]) / 10.0))
    height = int(math.ceil((transformed_bounds[3] - transformed_bounds[1]) / 10.0))
    dst_transform = from_bounds(
        transformed_bounds[0],
        transformed_bounds[1],
        transformed_bounds[2],
        transformed_bounds[3],
        width,
        height,
    )

    tif_path = output_dir / f"{item.id}_7band.tif"
    arrays = []
    for _, asset_name in BANDS:
        destination = np.zeros((height, width), dtype=np.uint16)
        with rasterio.open(item.assets[asset_name].href) as source:
            reproject(
                source=rasterio.band(source, 1),
                destination=destination,
                src_transform=source.transform,
                src_crs=source.crs,
                dst_transform=dst_transform,
                dst_crs=crs,
                src_nodata=source.nodata,
                dst_nodata=0,
                resampling=(
                    Resampling.nearest
                    if asset_name in ("B11", "B12", "SCL")
                    else Resampling.bilinear
                ),
            )
        arrays.append(destination)

    nodata = profile_source_nodata_ratio(arrays[0])
    if nodata >= 0.90:
        return {
            "status": "skipped",
            "reason": "over_90_percent_nodata_in_aoi",
            "provider": "planetary-computer",
            "scene_id": item.id,
        }

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": len(BANDS),
        "dtype": "uint16",
        "crs": crs,
        "transform": dst_transform,
        "nodata": 0,
        "compress": "deflate",
        "predictor": 2,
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
        )

    return {
        "status": "real",
        "provider": "planetary-computer",
        "scene_id": item.id,
        "acquired_at_utc": item.properties.get("datetime"),
        "aoi_cloud_pct": item.properties.get("eo:cloud_cover"),
        "tif": str(tif_path),
        "band_order": [display_name for display_name, _ in BANDS],
        "band_descriptions": [display_name for display_name, _ in BANDS],
        "crs": crs.to_string(),
        "width": width,
        "height": height,
        "dtype": "uint16",
        "size_bytes": tif_path.stat().st_size,
        "nodata": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Export usable Sentinel-2 scenes from 2018 onward")
    parser.add_argument("--aoi", type=Path, default=Path("data/aoi.geojson"))
    parser.add_argument("--start", default="2018-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--cloud-limit", type=float, default=30.0)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/full_2018"))
    parser.add_argument("--reserve-gb", type=float, default=10.0)
    args = parser.parse_args()

    free = shutil.disk_usage(args.output_dir.anchor or ".").free
    reserve_bytes = int(args.reserve_gb * 1024**3)
    if free - reserve_bytes <= 0:
        raise RuntimeError(
            f"Insufficient free disk space: {free / 1024**3:.2f} GB free, "
            f"{args.reserve_gb:.2f} GB reserve"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output_dir / "manifest.json"
    geometry = load_aoi(args.aoi)
    scenes = find_scenes(args.start, args.end, geometry, args.cloud_limit)
    existing = {}
    skipped = []
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        existing = {
            record["scene_id"]: record
            for record in previous.get("exports", [])
            if record.get("status") == "real"
        }
        skipped = previous.get("skipped", [])

    exports = list(existing.values())
    completed_ids = set(existing)
    print(f"Usable scenes found: {len(scenes)}")
    print(f"Already exported: {len(completed_ids)}")

    for index, item in enumerate(scenes, start=1):
        if item.id in completed_ids:
            continue
        print(f"[{index}/{len(scenes)}] Exporting {item.id}", flush=True)
        try:
            record = export_scene(item, geometry, args.output_dir)
            if record.get("status") == "skipped":
                skipped.append(record)
            else:
                exports.append(record)
                completed_ids.add(item.id)
        except Exception as exc:
            print(f"ERROR {item.id}: {exc}", flush=True)
            current_free = shutil.disk_usage(args.output_dir.anchor or ".").free
            if current_free < reserve_bytes:
                raise RuntimeError("Free disk space fell below safety reserve") from exc

        manifest = {
            "status": "real",
            "provider": "planetary-computer",
            "date_range": [args.start, args.end],
            "cloud_limit_pct": args.cloud_limit,
            "aoi": str(args.aoi),
            "band_order": [display_name for display_name, _ in BANDS],
            "exports": exports,
            "skipped": skipped,
            "scene_count_found": len(scenes),
            "export_count": len(exports),
            "failed_count": len(scenes) - len(completed_ids),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Completed exports: {len(completed_ids)}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
