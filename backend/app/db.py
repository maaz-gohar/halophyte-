import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

try:
    import psycopg
except Exception:
    psycopg = None

try:
    from app.config import settings
except ModuleNotFoundError:
    from backend.app.config import settings


def is_sqlite() -> bool:
    return settings.database_url.startswith("sqlite:")


def sqlite_path() -> Path:
    value = settings.database_url.removeprefix("sqlite:///")
    path = Path(value)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[1] / path
    return path


def init_db() -> None:
    if not is_sqlite():
        return
    path = sqlite_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS scenes (
            id TEXT PRIMARY KEY, scene_id TEXT UNIQUE, acquired_at_utc TEXT,
            tile TEXT, tile_cloud_pct REAL, scl_aoi_cloud_pct REAL,
            usable INTEGER DEFAULT 0, quality_score REAL, tide_level_m REAL,
            tide_source TEXT, tide_status TEXT, nodata_pct REAL,
            processed INTEGER DEFAULT 0, raster_path TEXT, is_demo INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS mangrove_maps (
            id TEXT PRIMARY KEY, scene_id TEXT, area_ha REAL, model_version TEXT,
            is_demo INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS channel_maps (
            id TEXT PRIMARY KEY, scene_id TEXT, total_length_m REAL, mean_width_m REAL,
            connected_components INTEGER, model_version TEXT, is_demo INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS channel_segments (
            id TEXT PRIMARY KEY, scene_id TEXT, width_m REAL, connected INTEGER,
            model_version TEXT, is_demo INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS changes (
            id TEXT PRIMARY KEY, type TEXT, geom TEXT, area_ha REAL,
            first_observed TEXT, last_observed TEXT, observations_count INTEGER DEFAULT 0,
            persistent INTEGER DEFAULT 0, confidence REAL, confidence_breakdown TEXT,
            is_demo INTEGER DEFAULT 0, from_scene TEXT, to_scene TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS relationships (
            id TEXT PRIMARY KEY, channel_change_id TEXT, mangrove_change_id TEXT,
            channel_first_observed TEXT, vegetation_decline_first_observed TEXT,
            order_ok INTEGER, distance_m REAL, support_score REAL, explanation TEXT,
            is_demo INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS alerts (
            id TEXT PRIMARY KEY, site_id TEXT, priority TEXT, status TEXT,
            confidence REAL, reason_text TEXT, evidence TEXT, is_demo INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS alert_notes (
            id TEXT PRIMARY KEY, alert_id TEXT, author TEXT, note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id TEXT PRIMARY KEY, status TEXT, started_at TEXT,
            completed_at TEXT, details TEXT
        );
        CREATE TABLE IF NOT EXISTS scene_products (
            id TEXT PRIMARY KEY, scene_id TEXT UNIQUE, date_utc TEXT,
            mangrove_area_ha REAL, water_area_ha REAL, channel_total_length_m REAL,
            mean_width_m REAL, connected_components INTEGER, quality_score REAL,
            overlay_urls TEXT, bounds TEXT, model_version TEXT,
            is_demo INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.close()


@contextmanager
def connection() -> Iterator:
    init_db()
    if is_sqlite():
        conn = sqlite3.connect(sqlite_path(), timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    else:
        if psycopg is None:
            raise RuntimeError("PostgreSQL support is unavailable")
        conn = psycopg.connect(settings.database_url, connect_timeout=15)
        try:
            yield conn
        finally:
            conn.close()


def query(sql: str, params=()):
    with connection() as conn:
        if is_sqlite():
            return [dict(row) for row in conn.execute(sql, params).fetchall()]
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description:
                columns = [col.name for col in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]
            conn.commit()
            return []


def execute(sql: str, params=()):
    with connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        cur.close()
