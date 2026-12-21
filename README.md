# Halophyte

Halophyte is a Korangi Creek mangrove and visible tidal-channel monitoring pilot.
The current dashboard is an illustrative demo. It must not be interpreted as
verified environmental findings.

## Structure

- `frontend/` - Vite + React interface
- `backend/` - FastAPI API
- `pipeline/` - satellite acquisition, processing, and evaluation
- `data/` - AOI and reference data (raw rasters are git-ignored)
- `docs/` - architecture and project documentation

## Local development

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run PostGIS locally with `docker compose up -d postgis`.

## Verification

```powershell
cd backend
..\backend\.venv\Scripts\python -m pytest -q tests

cd ..\frontend
npm run lint
npm test
npm run build
```
