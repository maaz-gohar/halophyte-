import argparse
import csv
import json
import math
from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path
from typing import Iterable
import planetary_computer

from pystac_client import Client
from shapely.geometry import shape
from pipeline.acquire.cloud import compute_scl_aoi_cloud_pct, scene_intersects_aoi


DEFAULT_AOI = Path("data/aoi.geojson")
DEFAULT_OUTPUT = Path("data/scene_inventory.csv")
DEFAULT_JSON_OUTPUT = Path("data/scene_inventory.json")
PLANETARY_COMPUTER_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
REQUIRED_ASSETS = ("B02", "B03", "B04", "B08", "B11", "B12", "SCL")


class ImageryProvider(ABC):
    @abstractmethod
    def inventory(self, geometry: dict, start_date: str, end_date: str,
                  cloud_limit_pct: float) -> list[dict]:
        pass


class PlanetaryComputerProvider(ImageryProvider):
    def inventory(self, geometry: dict, start_date: str, end_date: str,
                  cloud_limit_pct: float) -> list[dict]:
        catalog = Client.open(PLANETARY_COMPUTER_URL)
        search = catalog.search(
            collections=["sentinel-2-l2a"],
            intersects=geometry,
            datetime=f"{start_date}/{end_date}",
            query={"eo:cloud_cover": {"lt": 100}},
        )

        records = []
        for item in search.items():
            properties = item.properties or {}
            tile_cloud_cover = properties.get("eo:cloud_cover")
            signed_item = planetary_computer.sign(item)
            scl_aoi_cloud_pct = compute_scl_aoi_cloud_pct(
                signed_item,
                geometry,
            )
            asset_keys = set(item.assets)
            asset_names = {
                key: {
                    "href": asset.href,
                    "signed": False,
                    "available": True,
                }
                for key, asset in item.assets.items()
            }
            missing_assets = [name for name in REQUIRED_ASSETS if name not in asset_keys]
            usable = (
                tile_cloud_cover is not None
                and float(tile_cloud_cover) <= cloud_limit_pct
                and not missing_assets
                and scene_intersects_aoi(item, geometry)
                and (
                    scl_aoi_cloud_pct is not None
                    and scl_aoi_cloud_pct <= cloud_limit_pct
                )
            )
            tile_cloud_pct = (
                float(tile_cloud_cover) if tile_cloud_cover is not None else None
            )
            acquired = properties.get("datetime") or item.datetime.isoformat() if item.datetime else ""

            records.append({
                "scene_id": item.id,
                "acquired_at_utc": acquired,
                "year": int(acquired[:4]),
                "tile_cloud_pct": tile_cloud_pct,
                "scl_aoi_cloud_pct": scl_aoi_cloud_pct,
                "usable": usable,
                "missing_assets": missing_assets,
                "data_status": "real",
                "cloud_pct_source": "eo:cloud_cover",
                "asset_names": asset_names,
            })
        return records


class DemoImageryProvider(ImageryProvider):
    """Kept only to make missing provider configuration explicit."""

    def inventory(self, geometry: dict, start_date: str, end_date: str,
                  cloud_limit_pct: float) -> list[dict]:
        raise RuntimeError(
            "No inventory provider configured. demo data must never be reported as real."
        )


def get_provider(name: str) -> ImageryProvider:
    providers = {
        "planetary-computer": PlanetaryComputerProvider,
        "demo": DemoImageryProvider,
    }
    try:
        return providers[name]()
    except KeyError as exc:
        raise ValueError(f"Unknown imagery provider: {name}") from exc


def polygon_area_m2(geometry: dict) -> float:
    geom = shape(geometry)
    bounds = geom.bounds
    if bounds == (0.0, 0.0, 0.0, 0.0):
        raise ValueError("AOI has invalid bounds")

    center_lat = (bounds[1] + bounds[3]) / 2.0
    lon_m = 111320.0 * math.cos(math.radians(center_lat))
    lat_m = 110540.0
    exterior = geom.exterior.coords
    projected = [(lon * lon_m, lat * lat_m) for lon, lat in exterior]
    area = 0.0
    for (x1, y1), (x2, y2) in zip(projected, projected[1:] + projected[:1]):
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def estimate_scene_export_bytes(area_m2: float) -> int:
    # 16-bit Sentinel-2 bands, 10 m for B2/B3/B4/B8 and 20 m for B11/B12/SCL.
    ten_m_pixels = area_m2 / (10.0 * 10.0)
    twenty_m_pixels = area_m2 / (20.0 * 20.0)
    raw_bytes = (4 * ten_m_pixels + 3 * twenty_m_pixels) * 2
    return int(raw_bytes * 0.60)


def format_bytes(value: int) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(value)
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size /= 1024.0


def summarize(records: Iterable[dict], area_m2: float) -> list[dict]:
    per_year = {}
    per_scene_bytes = estimate_scene_export_bytes(area_m2)
    for record in records:
        year = record["year"]
        row = per_year.setdefault(year, {"year": year, "scenes": 0, "usable": 0})
        row["scenes"] += 1
        if record["usable"]:
            row["usable"] += 1

    rows = []
    for year in sorted(per_year):
        row = per_year[year]
        estimated_bytes = row["usable"] * per_scene_bytes
        rows.append({
            **row,
            "estimated_export_bytes": estimated_bytes,
            "estimated_export_size": format_bytes(estimated_bytes),
        })
    return rows


def write_inventory(csv_path: Path, json_path: Path, rows: list[dict],
                    records: list[dict], metadata: dict) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = [
            "year", "scenes", "usable",
            "estimated_export_bytes", "estimated_export_size",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    detail = {
        "status": "real",
        "provider": metadata["provider"],
        "aoi": str(metadata["aoi"]),
        "start_date": metadata["start_date"],
        "end_date": metadata["end_date"],
        "cloud_limit_pct": metadata["cloud_limit_pct"],
        "band_order": ["B2", "B3", "B4", "B8", "B11", "B12", "SCL"],
        "required_assets": list(REQUIRED_ASSETS),
        "aoi_area_m2_estimate": int(metadata["aoi_area_m2"]),
        "per_usable_scene_export_bytes_estimate": metadata["per_scene_bytes"],
        "per_usable_scene_export_size_estimate": format_bytes(metadata["per_scene_bytes"]),
        "yearly": rows,
        "scenes": [
            {
                key: value
                for key, value in record.items()
                if key != "asset_names"
            }
            for record in records
        ],
        "scene_count": len(records),
        "usable_count": sum(1 for record in records if record["usable"]),
        "estimate_method": "AOI-based 16-bit pixel estimate, 60% compression factor",
        "note": "Inventory contains real Planetary Computer metadata only. Export bytes are estimates.",
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(detail, indent=2), encoding="utf-8")


def load_feature_collection(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("type") != "FeatureCollection":
        raise ValueError("AOI must be a GeoJSON FeatureCollection")
    if not payload.get("features"):
        raise ValueError("AOI has no features")

    polygons = [feature["geometry"] for feature in payload["features"]]
    if len(polygons) == 1:
        return polygons[0]

    from shapely.geometry import GeometryCollection

    geometries = [shape(geometry) for geometry in polygons]
    return GeometryCollection(geometries).__geo_interface__


def main() -> None:
    parser = argparse.ArgumentParser(description="Inventory Sentinel-2 scenes without exporting rasters")
    parser.add_argument("--provider", default="planetary-computer")
    parser.add_argument("--aoi", type=Path, default=DEFAULT_AOI)
    parser.add_argument("--start", default="2018-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--cloud-limit", type=float, default=30.0)
    parser.add_argument("--csv-output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON_OUTPUT)
    args = parser.parse_args()

    geometry = load_feature_collection(args.aoi)
    provider = get_provider(args.provider)
    records = provider.inventory(
        geometry=geometry,
        start_date=args.start,
        end_date=args.end,
        cloud_limit_pct=args.cloud_limit,
    )

    aoi_area = polygon_area_m2(geometry)
    per_scene_bytes = estimate_scene_export_bytes(aoi_area)
    rows = summarize(records, aoi_area)
    write_inventory(
        args.csv_output,
        args.json_output,
        rows,
        records,
        {
            "provider": args.provider,
            "aoi": str(args.aoi),
            "start_date": args.start,
            "end_date": args.end,
            "cloud_limit_pct": args.cloud_limit,
            "aoi_area_m2": aoi_area,
            "per_scene_bytes": per_scene_bytes,
        },
    )

    print(f"Provider: {args.provider}")
    print(f"Date range: {args.start} to {args.end}")
    print(f"Scenes found: {len(records)}")
    print(f"Usable scenes (cloud <= {args.cloud_limit:.1f}%): "
          f"{sum(1 for record in records if record['usable'])}")
    print(f"Estimated per-usable-scene export: {format_bytes(per_scene_bytes)}")
    print("\nyear,scenes,usable,estimated_export_size")
    for row in rows:
        print(f"{row['year']},{row['scenes']},{row['usable']},{row['estimated_export_size']}")
    print(f"\nWrote {args.csv_output}")
    print(f"Wrote {args.json_output}")


if __name__ == "__main__":
    main()
