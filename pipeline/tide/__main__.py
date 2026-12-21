import argparse
import csv
import json
from pathlib import Path

from pipeline.tide.pairing import tide_match_pairs
from pipeline.tide.providers import (
    HarmonicTideProvider,
    ManualCsvTideProvider,
    PyTmdTideProvider,
    WebTideProvider,
)


def get_provider(name: str, manual_csv: Path, latitude: float, longitude: float):
    if name == "manual":
        return ManualCsvTideProvider(manual_csv)
    if name == "pytmd":
        return PyTmdTideProvider()
    if name == "web":
        return WebTideProvider(latitude, longitude)
    if name == "harmonic":
        return HarmonicTideProvider(Path("data/tide/harmonic_model.json"))
    raise ValueError(f"Unknown tide provider: {name}")


def load_scenes(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    scenes = payload.get("scenes")
    if scenes is None:
        raise ValueError("Inventory JSON must contain a scenes list")
    return scenes


def main() -> None:
    parser = argparse.ArgumentParser(description="Attach tide levels to inventoried scenes")
    parser.add_argument("--provider", choices=("manual", "pytmd", "web", "harmonic"), default="manual")
    parser.add_argument("--manual-csv", type=Path, default=Path("data/tide/manual.csv"))
    parser.add_argument("--inventory", type=Path, default=Path("data/scene_inventory.json"))
    parser.add_argument("--inventory-output", type=Path, default=Path("data/scene_inventory.json"))
    parser.add_argument("--output", type=Path, default=Path("data/scene_tides.csv"))
    parser.add_argument("--pairs-output", type=Path, default=Path("data/tide_pairs.json"))
    parser.add_argument("--latitude", type=float, default=24.78)
    parser.add_argument("--longitude", type=float, default=67.15)
    parser.add_argument("--tolerance-m", type=float, default=0.25)
    parser.add_argument("--maximum-pairs", type=int, default=1000)
    args = parser.parse_args()

    provider = get_provider(
        args.provider,
        args.manual_csv,
        args.latitude,
        args.longitude,
    )
    scenes = load_scenes(args.inventory)

    enriched = []
    for scene in scenes:
        record = dict(scene)
        if record.get("usable") and record.get("acquired_at_utc"):
            record.update(provider.tide_level(record["acquired_at_utc"]))
        else:
            record.update({
                "tide_level_m": None,
                "tide_source": "not_usable",
                "tide_status": "not_usable",
            })
        try:
            month = int(record["acquired_at_utc"][5:7])
        except (KeyError, TypeError, ValueError):
            month = None
        record["possible_weather_surge"] = bool(month == 6 or month in (9, 10, 11))
        record["tide_warning"] = (
            "possible weather surge; predicted tide is astronomical only"
            if record["possible_weather_surge"]
            else None
        )
        enriched.append(record)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "scene_id",
                "acquired_at_utc",
                "usable",
                "tile_cloud_pct",
                "tide_level_m",
                "tide_source",
                "tide_status",
                "possible_weather_surge",
                "tide_warning",
            ],
        )
        writer.writeheader()
        for scene in enriched:
            writer.writerow({
                field: scene.get(field)
                for field in writer.fieldnames
            })

    pairs = tide_match_pairs(enriched, args.tolerance_m, args.maximum_pairs)
    args.pairs_output.write_text(
        json.dumps({
            "provider": args.provider,
            "tolerance_m": args.tolerance_m,
            "pair_count": len(pairs),
            "pairs": pairs,
        }, indent=2),
        encoding="utf-8",
    )

    original_inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    original_inventory["tide"] = {
        "provider": args.provider,
        "tide_source_status": (
            "configured" if args.provider == "manual" and enriched
            and any(scene.get("tide_level_m") is not None for scene in enriched)
            else "no_data"
        ),
        "tolerance_m": args.tolerance_m,
        "pair_count": len(pairs),
    }
    original_inventory["scenes"] = [
        {
            key: value
            for key, value in scene.items()
            if key not in {"asset_names"}
        }
        for scene in enriched
    ]
    args.inventory_output.parent.mkdir(parents=True, exist_ok=True)
    args.inventory_output.write_text(
        json.dumps(original_inventory, indent=2),
        encoding="utf-8",
    )

    filled = sum(
        1 for scene in enriched
        if scene.get("usable") and scene.get("tide_level_m") is not None
    )
    print(f"Provider: {args.provider}")
    print(f"Scenes: {len(enriched)}")
    print(f"Usable scenes with tide levels: {filled}")
    print(f"Tide-matched pairs: {len(pairs)}")
    print(f"Wrote {args.output}")
    print(f"Wrote {args.pairs_output}")
    print(f"Wrote {args.inventory_output}")


if __name__ == "__main__":
    main()
