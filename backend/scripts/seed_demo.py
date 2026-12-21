"""Insert clearly labelled demo rows. Requires DEMO_SEED=true."""

from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.config import settings
from app.db import execute, is_sqlite


def main() -> int:
    if not settings.demo_seed:
        print("DEMO_SEED is not true; no demo rows inserted.")
        return 0
    sid = "DEMO-SCENE-001"
    execute(
        "INSERT OR REPLACE INTO scenes (id, scene_id, acquired_at_utc, usable, processed, is_demo, quality_score) VALUES (?, ?, ?, 1, 1, 1, 50)"
        if is_sqlite()
        else "INSERT INTO scenes (id, scene_id, acquired_at_utc, usable, processed, is_demo, quality_score) VALUES (%s, %s, %s, TRUE, TRUE, TRUE, 50) "
             "ON CONFLICT (scene_id) DO UPDATE SET is_demo=TRUE",
        (str(uuid.uuid4()), sid, "2026-01-01") if is_sqlite() else (str(uuid.uuid4()), sid, "2026-01-01"),
    )
    scene_product_id = str(uuid.uuid4())
    execute(
        "INSERT OR REPLACE INTO scene_products (id, scene_id, date_utc, mangrove_area_ha, quality_score, is_demo) "
        "VALUES (?, ?, ?, ?, ?, 1)"
        if is_sqlite()
        else "INSERT INTO scene_products (id, scene_id, date_utc, mangrove_area_ha, quality_score, is_demo) "
             "VALUES (%s, %s, %s, %s, %s, TRUE)",
        (scene_product_id, sid, "2026-01-01", 1.0, 50)
        if is_sqlite()
        else (scene_product_id, sid, "2026-01-01", 1.0, 50),
    )
    execute(
        "INSERT OR REPLACE INTO alerts (id, site_id, priority, status, confidence, reason_text, evidence, is_demo) "
        "VALUES (?, 'DEMO-SITE', 'LOW', 'needs_review', 1, 'Demo-only possible change', '[]', 1)"
        if is_sqlite()
        else "INSERT INTO alerts (id, site_id, priority, status, confidence, reason_text, evidence, is_demo) "
             "VALUES (%s, 'DEMO-SITE', 'LOW', 'needs_review', 1, 'Demo-only possible change', '[]', TRUE)",
        (str(uuid.uuid4()),) if is_sqlite() else (str(uuid.uuid4()),),
    )
    print("Inserted clearly labelled demo scene, product, and alert rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
