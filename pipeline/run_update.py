import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Disabled update runner stub; it does not process real data"
    )
    parser.add_argument("--inventory", type=Path, default=Path("data/scene_inventory.json"))
    parser.add_argument("--log", type=Path, default=Path("data/pipeline_runs.json"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    started = utc_now()
    status = "stub_not_executed"
    inventory_exists = args.inventory.exists()
    record = {
        "status": status,
        "dry_run": args.dry_run,
        "executable": False,
        "stub": True,
        "started_at": started,
        "completed_at": utc_now(),
        "inventory_exists": inventory_exists,
        "real_data_ready": False,
        "details": {
            "reason": "This runner is a stub. It does not acquire scenes, export rasters, fit tide models, or train/change-detect.",
            "idempotent": True,
            "resume_supported": False,
        },
    }
    args.log.parent.mkdir(parents=True, exist_ok=True)
    existing = []
    if args.log.exists():
        try:
            existing = json.loads(args.log.read_text(encoding="utf-8")).get("runs", [])
        except json.JSONDecodeError:
            existing = []
    existing.append(record)
    args.log.write_text(
        json.dumps({"runs": existing[-100:]}, indent=2),
        encoding="utf-8",
    )
    logging.info("Pipeline update logged to %s", args.log)
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
