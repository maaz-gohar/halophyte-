# Halophyte API

This FastAPI service is kept outside the frontend project at `D:\my-projects\halophyte-backend`.
Its current responses are illustrative sample data, not satellite analysis or validated findings.

## Run locally

From this directory, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API provides:

- `GET /api/health` — service status and data mode
- `GET /api/dashboard` — dashboard metrics and sample alerts
- `GET /api/alerts/{alert_id}` — one sample alert, or a 404 response
- `POST /api/analysis` — compare two uploaded GeoTIFFs and return loss/gain GeoJSON
- `GET /api/analysis/{analysis_id}/geojson` — retrieve a completed analysis
- `/docs` — interactive local API documentation

The frontend's Vite development server proxies `/api` requests to `127.0.0.1:8000`.

## Supabase and PostGIS setup

Set `DATABASE_URL` to the Supabase PostgreSQL Session pooler URL in `backend/.env`,
then run:

```powershell
cd backend
..\archive\halophyte-backend.original\.venv\Scripts\python.exe -m scripts.db_check
```

This applies pending SQL migrations, prints the PostGIS/PostgreSQL versions, and
lists the public tables. It is safe to rerun.
