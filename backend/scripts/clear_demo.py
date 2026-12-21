"""Remove only rows explicitly marked is_demo."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.db import execute, is_sqlite


def main() -> int:
    tables = ("scene_products", "alerts", "changes", "relationships", "channel_segments", "channel_maps", "mangrove_maps", "scenes")
    for table in tables:
        execute(f"DELETE FROM {table} WHERE is_demo = {'1' if is_sqlite() else 'TRUE'}")
    print("Removed demo-labelled rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
