import argparse
import json
import math
import shutil
import socket
import threading
import time
import os
import uuid
import csv
from datetime import date
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import numpy as np
import planetary_computer
import rasterio
from rasterio.crs import CRS
from pystac_client import Client
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds, transform_geom
from shapely.geometry import shape
from shapely.ops import unary_union

from pipeline.acquire.cloud import (
    CLOUD_SCL_CLASSES,
    compute_scl_aoi_cloud_pct,
    normalize_s2_reflectance,
    scene_intersects_aoi,
)
from pipeline.tide.providers import HarmonicTideProvider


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
REFLECTANCE_BANDS = frozenset(("B2", "B3", "B4", "B8", "B11", "B12"))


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
    for item in search.items():
        if not scene_intersects_aoi(item, geometry):
            continue
        if not all(asset in item.assets for _, asset in BANDS):
            continue
        signed = planetary_computer.sign(item)
        scl_pct = compute_scl_aoi_cloud_pct(signed, geometry)
        if scl_pct is not None and scl_pct <= cloud_limit:
            scenes.append((signed, scl_pct))
    return scenes


def parse_acquisition_date(item) -> str:
    acquired = item.properties.get("datetime") if item.properties else None
    return acquired[:10] if acquired else ""


def find_scenes_on_dates(
    dates: list[str],
    geometry: dict,
    cloud_limit: float,
) -> list[dict]:
    catalog = Client.open(PLANETARY_COMPUTER_URL)
    selections = []
    for acquisition_date in dates:
        search = catalog.search(
            collections=["sentinel-2-l2a"],
            intersects=geometry,
            datetime=f"{acquisition_date}/{acquisition_date}",
            query={"eo:cloud_cover": {"lt": 100}},
            sortby=[{"field": "eo:cloud_cover", "direction": "asc"}],
        )
        dated_scenes = []
        for item in search.items():
            if parse_acquisition_date(item) != acquisition_date:
                continue
            if not scene_intersects_aoi(item, geometry):
                continue
            if not all(asset in item.assets for _, asset in BANDS):
                continue
            signed = planetary_computer.sign(item)
            scl_pct = compute_scl_aoi_cloud_pct(signed, geometry)
            if scl_pct is not None and scl_pct <= cloud_limit:
                dated_scenes.append((signed, scl_pct))
        if not dated_scenes:
            raise RuntimeError(
                f"No usable AOI-overlapping Sentinel-2 scene found for {acquisition_date}"
            )
        dated_scenes.sort(key=lambda pair: pair[1])
        selections.append({
            "month": acquisition_date[:7],
            "acquisition_date": acquisition_date,
            "mean_scl_aoi_cloud_pct": round(
                sum(pct for _, pct in dated_scenes) / len(dated_scenes),
                6,
            ),
            "scenes": dated_scenes,
        })
    return selections


def blob_preflight(item) -> str:
    signed = planetary_computer.sign(item)
    scl_asset = signed.assets.get("SCL")
    if scl_asset is None:
        raise RuntimeError("Preflight item has no SCL asset")
    href = scl_asset.href
    host = urlparse(href).hostname
    if not host:
        raise RuntimeError("Signed SCL URL has no blob host")
    try:
        addresses = socket.getaddrinfo(host, 443)
    except socket.gaierror as error:
        raise RuntimeError(
            f"DNS preflight failed for blob host {host}: {error}"
        ) from error
    if not addresses:
        raise RuntimeError(f"DNS preflight returned no addresses for {host}")

    request = Request(href, headers={"Range": "bytes=0-0"}, method="GET")
    try:
        with urlopen(request, timeout=30) as response:
            response.read(1)
            if response.status not in (200, 206):
                raise RuntimeError(
                    f"HTTPS preflight failed for {host}: HTTP {response.status}"
                )
    except Exception as error:
        raise RuntimeError(
            f"HTTPS preflight failed for blob host {host}: {error}"
        ) from error
    return host


def select_monthly_dates(scenes):
    by_month = {}
    for item, aoi_cloud_pct in scenes:
        acquired = item.properties.get("datetime")
        if not acquired:
            continue
        month = acquired[:7]
        by_month.setdefault(month, {}).setdefault(acquired[:10], []).append(
            (item, aoi_cloud_pct)
        )

    selected = []
    for month in sorted(by_month):
        date_options = []
        for acquisition_date, dated_scenes in by_month[month].items():
            mean_cloud = sum(pct for _, pct in dated_scenes) / len(dated_scenes)
            date_options.append((mean_cloud, acquisition_date, dated_scenes))
        _, acquisition_date, dated_scenes = min(
            date_options,
            key=lambda option: (option[0], option[1]),
        )
        selected.append({
            "month": month,
            "acquisition_date": acquisition_date,
            "mean_scl_aoi_cloud_pct": round(min(date_options)[0], 6),
            "scenes": sorted(dated_scenes, key=lambda pair: pair[1]),
        })
    return selected


def destination_grid(geometry: dict, crs):
    bounds = shape(geometry).bounds
    transformed = transform_bounds("EPSG:4326", crs, *bounds, densify_pts=21)
    width = max(1, int(math.ceil((transformed[2] - transformed[0]) / 10.0)))
    height = max(1, int(math.ceil((transformed[3] - transformed[1]) / 10.0)))
    transform = from_bounds(
        transformed[0],
        transformed[1],
        transformed[2],
        transformed[3],
        width,
        height,
    )
    return transform, width, height


class DownloadProgress:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.bytes_done = 0
        self.retries = 0
        self.current_asset = "preflight"
        self.last_progress_at = time.monotonic()
        self.failed = []
        self.stop_event = threading.Event()

    def update(
        self,
        asset: str,
        bytes_added: int = 0,
        retry_added: int = 0,
    ) -> None:
        with self.lock:
            self.current_asset = asset
            self.bytes_done += bytes_added
            self.retries += retry_added
            if bytes_added > 0:
                self.last_progress_at = time.monotonic()

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "bytes_done": self.bytes_done,
                "retries": self.retries,
                "current_asset": self.current_asset,
                "last_progress_at": self.last_progress_at,
            }


def download_asset(
    item,
    asset_name: str,
    cache_path: Path,
    progress: DownloadProgress,
) -> Path:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.exists() and cache_path.stat().st_size > 0:
        progress.update(
            f"finished {item.id}/{asset_name}",
            bytes_added=cache_path.stat().st_size,
        )
        return cache_path

    for attempt in range(9):
        if progress.stop_event.is_set():
            raise RuntimeError("Stopped: no output or byte progress for 30 minutes")
        try:
            signed = planetary_computer.sign(item)
            href = signed.assets[asset_name].href
            host = urlparse(href).hostname
            if not host:
                raise RuntimeError(f"No host in signed URL for {asset_name}")
            progress.update(f"{item.id}/{asset_name}")
            request = Request(href, headers={"User-Agent": "halophyte-mosaic-export/1"})
            temp_path = cache_path.with_name(
                f".{cache_path.name}.{uuid.uuid4().hex}.part"
            )
            with urlopen(request, timeout=60) as response:
                with temp_path.open("wb") as handle:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        progress.update(
                            f"{item.id}/{asset_name}",
                            bytes_added=len(chunk),
                        )
            if temp_path.stat().st_size <= 0:
                temp_path.unlink(missing_ok=True)
                raise RuntimeError("Downloaded asset is empty")
            os.replace(temp_path, cache_path)
            return cache_path
        except Exception as error:
            if attempt >= 8:
                raise RuntimeError(
                    f"Asset download failed after 8 retries: "
                    f"{item.id}/{asset_name}: {error}"
                ) from error
            progress.update(
                f"{item.id}/{asset_name}",
                retry_added=1,
            )
            delay = min(120, 2 ** attempt * 2)
            print(
                f"RETRY {item.id}/{asset_name} "
                f"retry={attempt + 1}/8 delay={delay}s",
                flush=True,
            )
            time.sleep(delay)
    raise RuntimeError("Unreachable download state")


def merge_asset(local_path: Path, dst_crs, dst_transform, width, height,
                nearest: bool):
    destination = np.full((height, width), 0, dtype=np.uint16)
    with rasterio.open(local_path) as source:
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


def export_month_mosaic(
    selection: dict,
    geometry: dict,
    output_dir: Path,
    progress: DownloadProgress,
    concurrency: int = 3,
) -> dict:
    acquisition_date = selection["acquisition_date"]
    cache_dir = output_dir / "_asset_cache"
    jobs = []
    for item, _ in selection["scenes"]:
        for display_name, asset_name in BANDS:
            jobs.append((item, display_name, asset_name))

    downloaded = {}
    with ThreadPoolExecutor(max_workers=max(1, min(concurrency, 3))) as executor:
        futures = {
            executor.submit(
                download_asset,
                item,
                asset_name,
                cache_dir / item.id / f"{asset_name}.tif",
                progress,
            ): (item.id, display_name)
            for item, display_name, asset_name in jobs
        }
        for future in as_completed(futures):
            scene_id, display_name = futures[future]
            downloaded[(scene_id, display_name)] = future.result()

    first_item = selection["scenes"][0][0]
    aoi_center = shape(geometry).centroid
    utm_zone = int((aoi_center.x + 180.0) // 6.0) + 1
    north = aoi_center.y >= 0
    crs = CRS.from_epsg(32600 + utm_zone if north else 32700 + utm_zone)

    dst_transform, width, height = destination_grid(geometry, crs)
    mosaic = {
        display_name: np.zeros((height, width), dtype=np.float32)
        for display_name, _ in BANDS
    }
    reflectance_covered = {
        display_name: np.zeros((height, width), dtype=bool)
        for display_name in REFLECTANCE_BANDS
    }
    scl_covered = np.zeros((height, width), dtype=bool)

    for item, _ in selection["scenes"]:
        for display_name, asset_name in BANDS:
            nearest = asset_name in ("B11", "B12", "SCL")
            raw = merge_asset(
                downloaded[(item.id, display_name)],
                crs,
                dst_transform,
                width,
                height,
                nearest,
            )
            valid = raw != 0
            if display_name == "SCL":
                mosaic[display_name][valid & ~scl_covered] = raw[valid & ~scl_covered]
                scl_covered |= valid
                continue

            valid_band = valid & ~reflectance_covered[display_name]
            if np.any(valid_band):
                normalized, reflectance_metadata = normalize_s2_reflectance(
                    raw,
                    item.assets[asset_name],
                    item,
                )
                mosaic[display_name][valid_band] = normalized[valid_band]
                reflectance_covered[display_name] |= valid_band

    aoi_in_mosaic_crs = transform_geom("EPSG:4326", crs, shape(geometry))
    outside_aoi = geometry_mask(
        [aoi_in_mosaic_crs],
        out_shape=(height, width),
        transform=dst_transform,
        invert=False,
    )
    for display_name in REFLECTANCE_BANDS:
        mosaic[display_name][outside_aoi] = np.nan
    mosaic["SCL"][outside_aoi] = 0

    filename = f"{acquisition_date}_mosaic_7band.tif"
    tif_path = output_dir / filename
    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": len(BANDS),
        "dtype": "float32",
        "crs": crs,
        "transform": dst_transform,
        "nodata": np.nan,
        "compress": "deflate",
        "predictor": 3,
    }
    with rasterio.open(tif_path, "w", **profile) as destination:
        for index, (display_name, _) in enumerate(BANDS, start=1):
            output = mosaic[display_name]
            if display_name == "SCL":
                output = output.astype(np.float32)
            destination.write(output, index)
            destination.set_band_description(index, display_name)
        destination.update_tags(
            provider="Planetary Computer",
            data_status="real",
            mosaic_acquisition_date=acquisition_date,
            month=selection["month"],
            source_scene_ids=",".join(item.id for item, _ in selection["scenes"]),
            band_order="B2,B3,B4,B8,B11,B12,SCL",
            reflectance_normalized="true",
            reflectance_units="surface_reflectance",
        )

    scl = mosaic["SCL"]
    valid_scl = scl != 0
    if np.any(valid_scl):
        cloud_mask = np.isin(scl[valid_scl], tuple(CLOUD_SCL_CLASSES))
        mosaic_cloud_pct = round(
            float(np.count_nonzero(cloud_mask) * 100.0 / cloud_mask.size),
            6,
        )
    else:
        mosaic_cloud_pct = None

    return {
        "status": "real",
        "provider": "planetary-computer",
        "acquisition_date": acquisition_date,
        "month": selection["month"],
        "scene_ids": [item.id for item, _ in selection["scenes"]],
        "mean_scl_aoi_cloud_pct": selection["mean_scl_aoi_cloud_pct"],
        "mosaic_scl_aoi_cloud_pct": mosaic_cloud_pct,
        "tif": str(tif_path),
        "band_order": [display_name for display_name, _ in BANDS],
        "crs": crs.to_string(),
        "width": width,
        "height": height,
        "dtype": "float32",
        "size_bytes": tif_path.stat().st_size,
    }


def estimate_mosaic_bytes(width: int, height: int, count: int) -> int:
    return int(width * height * count * 4 * 0.55)


def validate_mosaic(path: Path) -> dict:
    with rasterio.open(path) as source:
        descriptions = [description or "" for description in source.descriptions]
        required = ["B2", "B3", "B4", "B8", "B11", "B12", "SCL"]
        missing = [name for name in required if name not in descriptions]
        if missing:
            raise RuntimeError(
                f"Mosaic lacks band descriptions: {missing}: {path}"
            )
        tags = source.tags()
        if tags.get("reflectance_normalized") != "true":
            raise RuntimeError(
                f"Mosaic lacks reflectance_normalized=true tag: {path}"
            )
        index = {name: descriptions.index(name) + 1 for name in required}
        scl = source.read(index["SCL"]).astype(np.float32)
        valid_scl = scl != 0
        if np.any(valid_scl):
            cloud_pct = round(
                float(np.count_nonzero(
                    np.isin(scl[valid_scl], tuple(CLOUD_SCL_CLASSES))
                ) * 100.0 / valid_scl.sum()),
                6,
            )
        else:
            cloud_pct = None
        blue = source.read(index["B2"]).astype(np.float32)
        nodata_mask = (~np.isfinite(blue)) | (blue == 0)
        if nodata_mask.size:
            nodata_pct = round(
                float(np.count_nonzero(nodata_mask) * 100.0 / nodata_mask.size),
                6,
            )
        else:
            nodata_pct = None
        return {
            "aoi_cloud_pct": cloud_pct,
            "nodata_pct": nodata_pct,
        }


def start_progress_monitors(progress: DownloadProgress):
    def monitor() -> None:
        while not progress.stop_event.is_set():
            time.sleep(60)
            snapshot = progress.snapshot()
            idle = time.monotonic() - snapshot["last_progress_at"]
            print(
                f"HEARTBEAT asset={snapshot['current_asset']} "
                f"bytes={snapshot['bytes_done']} retries={snapshot['retries']} "
                f"idle_seconds={int(idle)}",
                flush=True,
            )
            if idle >= 1800:
                progress.stop_event.set()
                print(
                    "STOPPING: no new output file or byte progress for 30 minutes",
                    flush=True,
                )

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    return thread


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export one normalized monthly Sentinel-2 mosaic per acquisition date"
    )
    parser.add_argument("--aoi", type=Path, default=Path("data/aoi.geojson"))
    parser.add_argument("--start", default="2018-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--cloud-limit", type=float, default=30.0)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/monthly_mosaics"))
    parser.add_argument("--reserve-gb", type=float, default=10.0)
    parser.add_argument(
        "--dates",
        nargs="+",
        help="Exact acquisition dates to export, for example 2025-03-08",
    )
    parser.add_argument("--concurrency", type=int, choices=(2, 3), default=3)
    parser.add_argument("--nodata-limit", type=float, default=10.0)
    parser.add_argument("--confirm", action="store_true",
                        help="Confirm that the reported live download/export will start")
    args = parser.parse_args()

    free = shutil.disk_usage(args.output_dir.anchor or ".").free
    reserve_bytes = int(args.reserve_gb * 1024**3)
    if free - reserve_bytes <= 0:
        raise RuntimeError(
            f"Insufficient free disk space: {free / 1024**3:.2f} GB free, "
            f"{args.reserve_gb:.2f} GB reserve"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    geometry = load_aoi(args.aoi)
    if args.dates:
        try:
            catalog = Client.open(PLANETARY_COMPUTER_URL)
            for acquisition_date in args.dates:
                date.fromisoformat(acquisition_date)
                search = catalog.search(
                    collections=["sentinel-2-l2a"],
                    intersects=geometry,
                    datetime=f"{acquisition_date}/{acquisition_date}",
                    max_items=1,
                )
                first = next(search.items(), None)
                if first is None:
                    raise RuntimeError(
                        f"Preflight found no STAC scene for {acquisition_date}"
                    )
                host = blob_preflight(first)
                print(
                    f"PREFLIGHT OK date={acquisition_date} blob_host={host}",
                    flush=True,
                )
        except Exception as error:
            raise RuntimeError(
                f"DNS + HTTPS preflight aborted: {error}"
            ) from error
        monthly = find_scenes_on_dates(
            args.dates,
            geometry,
            args.cloud_limit,
        )
    else:
        scenes = find_scenes(args.start, args.end, geometry, args.cloud_limit)
        monthly = select_monthly_dates(scenes)
    crs_hint = "EPSG:32642"
    temp_bounds = transform_bounds(
        "EPSG:4326",
        crs_hint,
        *shape(geometry).bounds,
        densify_pts=21,
    )
    estimated_width = max(1, int(math.ceil((temp_bounds[2] - temp_bounds[0]) / 10.0)))
    estimated_height = max(1, int(math.ceil((temp_bounds[3] - temp_bounds[1]) / 10.0)))
    estimated_bytes = len(monthly) * estimate_mosaic_bytes(
        estimated_width,
        estimated_height,
        len(BANDS),
    )

    print(f"Monthly mosaics selected: {len(monthly)}")
    print(f"Estimated output size: {estimated_bytes / 1024**3:.2f} GB "
          "(planning estimate; depends on compression)")
    print("Estimated ETA: unavailable until live export timing is benchmarked")
    for selection in monthly:
        print(
            f"{selection['month']} -> {selection['acquisition_date']} "
            f"(SCL AOI cloud {selection['mean_scl_aoi_cloud_pct']:.3f}%)"
        )

    if not args.confirm:
        print("Download/export NOT started. Rerun with --confirm to start.")
        return

    manifest_path = args.output_dir / "manifest.json"
    failures_path = args.output_dir / "failures.json"
    existing = {}
    skipped = []
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        existing = {
            record["acquisition_date"]: record
            for record in previous.get("exports", [])
            if record.get("status") == "real"
            and Path(record.get("tif", "")).exists()
        }
        skipped = previous.get("skipped", [])

    failures = {}
    if failures_path.exists():
        try:
            failures = json.loads(failures_path.read_text(encoding="utf-8")).get(
                "failures",
                {},
            )
        except json.JSONDecodeError:
            failures = {}

    exports = list(existing.values())
    completed_dates = set(existing)
    progress = DownloadProgress()
    start_progress_monitors(progress)
    tide_provider = HarmonicTideProvider(Path("data/tide/harmonic_model.json"))
    quality_rows = []
    for index, selection in enumerate(monthly, start=1):
        acquisition_date = selection["acquisition_date"]
        existing_path = args.output_dir / f"{acquisition_date}_mosaic_7band.tif"
        if existing_path.exists():
            try:
                quality = validate_mosaic(existing_path)
                progress.update(
                    f"finished {acquisition_date}",
                    bytes_added=existing_path.stat().st_size,
                )
                record = {
                    "status": "real",
                    "acquisition_date": acquisition_date,
                    "tif": str(existing_path),
                    "size_bytes": existing_path.stat().st_size,
                    "mosaic_scl_aoi_cloud_pct": quality["aoi_cloud_pct"],
                    "nodata_pct": quality["nodata_pct"],
                }
                if acquisition_date not in completed_dates:
                    exports.append(record)
                    completed_dates.add(acquisition_date)
                failures.pop(acquisition_date, None)
                tide = tide_provider.tide_level(
                    f"{acquisition_date}T06:12:00Z"
                )
                quality_rows.append({
                    "date": acquisition_date,
                    "aoi_cloud_pct": quality["aoi_cloud_pct"],
                    "nodata_pct": quality["nodata_pct"],
                    "tide_level_m": tide["tide_level_m"],
                    "tide_source": tide["tide_source"],
                    "usable": bool(
                        quality["aoi_cloud_pct"] is not None
                        and quality["aoi_cloud_pct"] <= args.cloud_limit
                        and quality["nodata_pct"] is not None
                        and quality["nodata_pct"] <= args.nodata_limit
                    ),
                })
                continue
            except Exception as exc:
                failures[acquisition_date] = str(exc)
                print(f"VALIDATION ERROR {acquisition_date}: {exc}", flush=True)
                continue
        if acquisition_date in completed_dates:
            continue
        if progress.stop_event.is_set():
            raise RuntimeError(
                "Stopped: no new output file or byte progress for 30 minutes"
            )
        print(
            f"[{index}/{len(monthly)}] Exporting mosaic {acquisition_date}",
            flush=True,
        )
        try:
            record = export_month_mosaic(
                selection,
                geometry,
                args.output_dir,
                progress,
                args.concurrency,
            )
            quality = validate_mosaic(Path(record["tif"]))
            record["mosaic_scl_aoi_cloud_pct"] = quality["aoi_cloud_pct"]
            record["nodata_pct"] = quality["nodata_pct"]
            exports.append(record)
            completed_dates.add(acquisition_date)
            failures.pop(acquisition_date, None)
            tide = tide_provider.tide_level(
                f"{acquisition_date}T06:12:00Z"
            )
            quality_rows.append({
                "date": acquisition_date,
                "aoi_cloud_pct": quality["aoi_cloud_pct"],
                "nodata_pct": quality["nodata_pct"],
                "tide_level_m": tide["tide_level_m"],
                "tide_source": tide["tide_source"],
                "usable": bool(
                    quality["aoi_cloud_pct"] is not None
                    and quality["aoi_cloud_pct"] <= args.cloud_limit
                    and quality["nodata_pct"] is not None
                    and quality["nodata_pct"] <= args.nodata_limit
                ),
            })
        except Exception as exc:
            print(f"ERROR {acquisition_date}: {exc}", flush=True)
            failures[acquisition_date] = str(exc)
            skipped.append({
                "acquisition_date": acquisition_date,
                "status": "skipped",
                "reason": str(exc),
            })

        manifest = {
            "status": "real",
            "provider": "planetary-computer",
            "date_range": [args.start, args.end],
            "cloud_limit_pct": args.cloud_limit,
            "aoi": str(args.aoi),
            "one_mosaic_per_acquisition_date": True,
            "reflectance_normalized": True,
            "band_order": [display_name for display_name, _ in BANDS],
            "exports": exports,
            "skipped": skipped,
            "monthly_mosaic_count": len(monthly),
            "export_count": len(exports),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        failures_path.write_text(
            json.dumps({"failures": failures}, indent=2),
            encoding="utf-8",
        )

    quality_output = Path("data/processed/scene_quality.csv")
    quality_output.parent.mkdir(parents=True, exist_ok=True)
    by_date = {row["date"]: row for row in quality_rows}
    with quality_output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "date",
                "aoi_cloud_pct",
                "nodata_pct",
                "tide_level_m",
                "tide_source",
                "usable",
            ],
        )
        writer.writeheader()
        writer.writerows([by_date[d] for d in sorted(by_date)])

    progress.stop_event.set()
    print(f"Completed mosaics: {len(completed_dates)}")
    print(f"Manifest: {manifest_path}")
    print(f"Failures: {failures_path}")
    print(f"Quality CSV: {quality_output}")


if __name__ == "__main__":
    main()
