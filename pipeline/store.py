import json
import sqlite3
import uuid
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

try:
    import psycopg
except Exception:
    psycopg = None

try:
    from backend.app.config import settings
except Exception:
    from app.config import settings


ROOT = Path(__file__).resolve().parents[1]


def is_sqlite():
    return settings.database_url.startswith("sqlite:")


def sqlite_path():
    value = settings.database_url.removeprefix("sqlite:///")
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / "backend" / path
    return path.resolve()


def local_overlay_url(scene_id, filename):
    return f"/static/processed/overlays/{scene_id}/{filename}"


def clear_demo(conn):
    if is_sqlite():
        cur = conn.cursor()
        for table in ("scene_products", "mangrove_maps", "alerts", "changes", "relationships", "channel_segments", "channel_maps", "scenes"):
            try:
                cur.execute(f"DELETE FROM {table} WHERE is_demo = 1")
            except sqlite3.OperationalError:
                pass
        conn.commit()
    else:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM relationships WHERE is_demo")
            cur.execute("DELETE FROM changes WHERE is_demo")
            cur.execute("DELETE FROM alerts WHERE is_demo")
            cur.execute("DELETE FROM scene_products WHERE is_demo")
            cur.execute(
                "DELETE FROM mangrove_maps WHERE scene_id IN "
                "(SELECT id FROM scenes WHERE is_demo)"
            )
            cur.execute("DELETE FROM scenes WHERE is_demo")
        conn.commit()


def upsert_processed(summary_path):
    rows = []
    with Path(summary_path).open("r", newline="", encoding="utf-8") as handle:
        import csv
        rows = list(csv.DictReader(handle))
    if is_sqlite():
        conn = sqlite3.connect(sqlite_path())
        conn.row_factory = sqlite3.Row
        clear_demo(conn)
        cur = conn.cursor()
        for row in rows:
            scene_id = row["scene_id"]
            scene_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, scene_id))
            cur.execute(
                "INSERT INTO scenes (id, scene_id, acquired_at_utc, scl_aoi_cloud_pct, nodata_pct, usable, quality_score, tide_level_m, tide_source, tide_status, processed, is_demo) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0) "
                "ON CONFLICT(scene_id) DO UPDATE SET acquired_at_utc=excluded.acquired_at_utc, "
                "scl_aoi_cloud_pct=excluded.scl_aoi_cloud_pct, nodata_pct=excluded.nodata_pct, "
                "usable=excluded.usable, quality_score=excluded.quality_score, tide_level_m=excluded.tide_level_m, "
                "tide_source=excluded.tide_source, tide_status=excluded.tide_status, processed=1, is_demo=0",
                (
                    scene_uuid, scene_id, row["date_utc"], float(row["aoi_cloud_pct"]),
                    float(row["nodata_pct"]), int(row["usable"].lower() == "true"),
                    float(row["quality_score"]), float(row["tide_level_m"]),
                    row["tide_source"], row["tide_status"],
                ),
            )
            date = row["date_utc"][:10]
            overlay_dir = ROOT / "data" / "processed" / "overlays" / date
            bounds = json.loads((overlay_dir / "bounds.json").read_text(encoding="utf-8")).get("bounds")
            overlay_urls = {
                "mangrove": local_overlay_url(date, "mangrove.png"),
                "mangrove_geojson": local_overlay_url(date, "mangrove.geojson"),
                "channels": local_overlay_url(date, "channels.geojson"),
                "changes": local_overlay_url(date, "changes.geojson"),
            }
            cur.execute(
                "INSERT OR REPLACE INTO scene_products "
                "(id, scene_id, date_utc, mangrove_area_ha, water_area_ha, channel_total_length_m, "
                "mean_width_m, connected_components, quality_score, overlay_urls, bounds, model_version, is_demo) "
                "VALUES (?, ?, ?, ?, ?, NULL, NULL, NULL, ?, ?, ?, 'milestone1-rf-v1', 0)",
                (
                    str(uuid.uuid5(uuid.NAMESPACE_URL, f"product:{scene_id}")),
                    scene_id, row["date_utc"], float(row["mangrove_area_ha"]),
                    float(row["water_area_ha"]), float(row["quality_score"]),
                    json.dumps(overlay_urls), json.dumps({"bounds": bounds}),
                ),
            )
            mangrove_geo = json.loads((overlay_dir / "mangrove.geojson").read_text(encoding="utf-8"))
            cur.execute(
                "INSERT OR REPLACE INTO mangrove_maps "
                "(id, scene_id, area_ha, model_version, is_demo) VALUES (?, ?, ?, 'milestone1-rf-v1', 0)",
                (
                    str(uuid.uuid5(uuid.NAMESPACE_URL, f"mangrove:{scene_id}")),
                    scene_uuid,
                    float(row["mangrove_area_ha"]),
                ),
            )
        conn.commit()
        conn.close()
        return len(rows)

    if psycopg is None:
        raise RuntimeError("PostgreSQL driver unavailable")
    conn = psycopg.connect(settings.database_url, connect_timeout=15)
    clear_demo(conn)
    with conn.cursor() as cur:
        for row in rows:
            scene_id = row["scene_id"]
            scene_uuid = uuid.uuid5(uuid.NAMESPACE_URL, scene_id)
            cur.execute(
                "INSERT INTO scenes (id, scene_id, acquired_at_utc, scl_aoi_cloud_pct, nodata_pct, "
                "usable, quality_score, tide_level_m, tide_source, tide_status, processed, is_demo) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true,false) "
                "ON CONFLICT (scene_id) DO UPDATE SET acquired_at_utc=EXCLUDED.acquired_at_utc, "
                "scl_aoi_cloud_pct=EXCLUDED.scl_aoi_cloud_pct, nodata_pct=EXCLUDED.nodata_pct, "
                "usable=EXCLUDED.usable, quality_score=EXCLUDED.quality_score, tide_level_m=EXCLUDED.tide_level_m, "
                "tide_source=EXCLUDED.tide_source, tide_status=EXCLUDED.tide_status, processed=true, is_demo=false",
                (
                    scene_uuid, scene_id, row["date_utc"], float(row["aoi_cloud_pct"]),
                    float(row["nodata_pct"]), row["usable"].lower() == "true",
                    float(row["quality_score"]), float(row["tide_level_m"]),
                    row["tide_source"], row["tide_status"],
                ),
            )
            date = row["date_utc"][:10]
            overlay_dir = ROOT / "data" / "processed" / "overlays" / date
            bounds = json.loads((overlay_dir / "bounds.json").read_text(encoding="utf-8")).get("bounds")
            overlay_urls = {
                "mangrove": local_overlay_url(date, "mangrove.png"),
                "mangrove_geojson": local_overlay_url(date, "mangrove.geojson"),
                "channels": local_overlay_url(date, "channels.geojson"),
                "changes": local_overlay_url(date, "changes.geojson"),
            }
            cur.execute(
                "INSERT INTO scene_products "
                "(id, scene_id, date_utc, mangrove_area_ha, water_area_ha, quality_score, "
                "overlay_urls, bounds, model_version, is_demo) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'milestone1-rf-v1',false) "
                "ON CONFLICT (scene_id) DO UPDATE SET date_utc=EXCLUDED.date_utc, "
                "mangrove_area_ha=EXCLUDED.mangrove_area_ha, water_area_ha=EXCLUDED.water_area_ha, "
                "quality_score=EXCLUDED.quality_score, overlay_urls=EXCLUDED.overlay_urls, "
                "bounds=EXCLUDED.bounds, model_version=EXCLUDED.model_version, is_demo=false",
                (
                    uuid.uuid5(uuid.NAMESPACE_URL, f"product:{scene_id}"),
                    scene_id, row["date_utc"], float(row["mangrove_area_ha"]),
                    float(row["water_area_ha"]), float(row["quality_score"]),
                    json.dumps(overlay_urls), json.dumps({"bounds": bounds}),
                ),
            )
            mangrove_geo = json.loads((overlay_dir / "mangrove.geojson").read_text(encoding="utf-8"))
            features = mangrove_geo.get("features", [])
            if features:
                polygons = unary_union([shape(feature["geometry"]) for feature in features])
                geom_geojson = json.dumps(mapping(polygons))
                cur.execute("DELETE FROM mangrove_maps WHERE scene_id = %s", (scene_uuid,))
                cur.execute(
                    "INSERT INTO mangrove_maps (id, scene_id, area_ha, geom, model_version) "
                    "VALUES (%s,%s,%s,ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),%s)",
                    (
                        uuid.uuid5(uuid.NAMESPACE_URL, f"mangrove:{scene_id}"),
                        scene_uuid,
                        float(row["mangrove_area_ha"]),
                        geom_geojson,
                        "milestone1-rf-v1",
                    ),
                )
    conn.commit()
    conn.close()
    return len(rows)


if __name__ == "__main__":
    count = upsert_processed(ROOT / "data" / "processed" / "scene_summary.csv")
    print(f"Ingested {count} real scene products")
