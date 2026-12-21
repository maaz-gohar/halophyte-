"""Apply SQL migrations and verify the configured PostGIS database."""

from pathlib import Path
import sys

from dotenv import load_dotenv

try:
    import psycopg2
    from psycopg2 import extensions

    DB_DRIVER = "psycopg2"
except Exception:
    psycopg2 = None
    try:
        import psycopg

        DB_DRIVER = "psycopg"
    except Exception:
        psycopg = None
        DB_DRIVER = None

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"
BACKEND_DIR = Path(__file__).resolve().parents[1]


load_dotenv(BACKEND_DIR / ".env")

from app.config import settings


def database_url() -> str:
    url = settings.database_url.strip()
    if not url or url.startswith("sqlite"):
        raise RuntimeError(
            "DATABASE_URL is missing or SQLite is still configured. "
            "Set the Supabase PostgreSQL Session pooler URL in backend/.env."
        )
    return url


def apply_migrations(conn) -> list[str]:
    applied = []
    migrations = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migrations:
        raise RuntimeError(f"No SQL migrations found in {MIGRATIONS_DIR}")

    with conn.cursor() as cursor:
        for migration in migrations:
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(filename TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
            )
            cursor.execute(
                "SELECT 1 FROM schema_migrations WHERE filename = %s",
                (migration.name,),
            )
            if cursor.fetchone():
                continue
            cursor.execute(migration.read_text(encoding="utf-8"))
            cursor.execute(
                "INSERT INTO schema_migrations (filename) VALUES (%s)",
                (migration.name,),
            )
            applied.append(migration.name)
        conn.commit()
    return applied


def main() -> int:
    load_dotenv()
    try:
        url = database_url()
        if DB_DRIVER == "psycopg2":
            conn = psycopg2.connect(url, connect_timeout=15)
        elif DB_DRIVER == "psycopg":
            conn = psycopg.connect(url, connect_timeout=15)
        else:
            raise RuntimeError("No PostgreSQL driver is available")

        with conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT PostGIS_Version(), Version()")
                postgis_version, postgres_version = cursor.fetchone()

            applied = apply_migrations(conn)

            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                    """
                )
                tables = [row[0] for row in cursor.fetchall()]
                counts = {}
                for table in tables:
                    cursor.execute(f'Select COUNT(*) FROM "{table}"')
                    counts[table] = cursor.fetchone()[0]

        print("Database connection: OK")
        print(f"PostGIS version: {postgis_version}")
        print(f"PostgreSQL version: {postgres_version.split(',')[0]}")
        print(f"Migrations applied: {', '.join(applied) if applied else 'none (already applied)'}")
        print("Public tables:")
        for table in tables:
            print(f"  - {table}")
        print("Table row counts:")
        for table, count in counts.items():
            print(f"  - {table}: {count}")
        return 0
    except Exception as exc:
        print(f"Database check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
