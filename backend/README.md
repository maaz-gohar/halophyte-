# Halophyte API

The FastAPI service is the read/write boundary for Halophyte data.

See the repository [README](../README.md) for full project architecture,
pipeline setup, deployment and data contracts.

## Run

```powershell
cd D:\my-projects\halophyte-project\backend
$env:APP_ENV="test"
$env:DATABASE_URL="sqlite:///./halophyte-test.db"
$env:DEMO_SEED="false"
$env:READ_ONLY="false"
$env:ADMIN_API_KEY="local-admin-key"
$env:CORS_ORIGINS="http://127.0.0.1:5173,http://localhost:5173"
py -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
```

The interactive schema is at http://127.0.0.1:8002/docs.

## Database

Set `DATABASE_URL` to a Supabase Session pooler URL for production/PostGIS.
SQLite is allowed only when `APP_ENV=test`.

```powershell
py -m scripts.db_check
```

Migrations live in `migrations/` and are applied by `db_check.py`.
