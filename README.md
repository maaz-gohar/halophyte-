# Halophyte

Halophyte is a monorepo for a decision-support pilot covering mangrove and
visible tidal-channel monitoring in the Korangi Creek area of Karachi,
Pakistan. It combines Sentinel-2 imagery, spatial labels, spectral mapping,
tidal context, a PostGIS database, a FastAPI service and a React/Leaflet
interface.

This repository is for research and field-review prioritization. It does not
confirm environmental damage, cause, land ownership, or field conditions.
Satellite classifications and experimental comparisons require verification
before operational use.

## Current Status

The first real end-to-end slice is implemented:

- Three real Sentinel-2 mosaics are present for 2025-03-08, 2025-04-02 and
  2025-04-27.
- Labels in `data/reference/labels_points.geojson` and
  `data/reference/labels_polygons.geojson` are validated and spatially split.
- Random Forest and threshold baseline mapping are reproducible.
- Mangrove and water mask PNG/GeoJSON products and per-date GeoTIFF masks exist.
- Supabase/PostGIS can store scenes, scene products and mangrove maps.
- The API distinguishes `empty`, `demo` and `processed` data.
- The UI is API-driven and shows honest loading, empty and error states.

Channel measurements remain provisional until a real channel reference
skeleton is available. No changes or alerts are currently fabricated.

## Repository Layout

```text
backend/                 FastAPI, database access and SQL migrations
  app/
    routes/              Dashboard, scenes, map, alerts, exports and experimental API
  scripts/               Database check, demo seed and demo clear
  tests/                 Pytest suite
data/
  aoi.geojson            Fixed Korangi Creek study area
  reference/             QGIS labels and reference products
  raw/                   Downloaded regenerable Sentinel-2 rasters
  processed/             Scene summaries, overlays and per-date masks
  tide/                  Tide observations and harmonic model
docs/
  api_contract.md        Exact API response contract
  data_contract.md       Pipeline output contract
  run_local.md           Windows local setup
  deploy.md              Supabase, Render and Vercel deployment
  results/               Mapping report and evaluation JSON
frontend/
  src/api/               API client and fetch hook
  src/components/        Shared UI and MapView components
  src/pages/             Overview, map, alerts, scenes and export pages
pipeline/
  acquire/               Inventory and monthly Sentinel-2 mosaic export
  evaluate/              Existing mapping/tide evaluation helpers
  tide/                  Tide providers and fitting
  milestone1.py          First real label/mapping/product pipeline
  store.py               Idempotent SQLite/PostgreSQL ingestion
```

## Architecture

1. Sentinel-2 mosaics are exported from Microsoft Planetary Computer STAC assets.
2. Reference labels are matched to the raster CRS and rejected if unknown,
   outside the raster or covered by nodata/cloud/shadow classes.
3. Features include six spectral bands, NDVI, NDWI, MNDWI and 3x3 means.
4. Labels are assigned to 0.02-degree spatial blocks. One split is used for
   training, one for validation and one for test evaluation.
5. A balanced Random Forest and a separate mangrove threshold baseline are
   evaluated. Test blocks are not used to tune the model.
6. Mangrove/water masks are generated and written as PNG, GeoJSON and GeoTIFF.
7. `pipeline/store.py` upserts scenes and scene products. Demo rows are removed
   from tables explicitly marked `is_demo=true`.
8. FastAPI reads database rows and exports. The React UI does not calculate or
   fabricate monitoring metrics.

## Data Contracts

The exact endpoint shapes are in `docs/api_contract.md`.

The pipeline output contract is in `docs/data_contract.md`. Important products:

- `data/processed/scene_summary.csv`
- `data/processed/overlays/<date>/mangrove.png`
- `data/processed/overlays/<date>/mangrove.geojson`
- `data/processed/overlays/<date>/water.geojson`
- `data/processed/overlays/<date>/channels.geojson`
- `data/processed/overlays/<date>/changes.geojson`
- `data/processed/overlays/<date>/bounds.json`
- `data/processed/<date>/mangrove_mask.tif`
- `data/processed/<date>/water_mask.tif`

Per-date mask and output GeoTIFF data use the Sentinel-2 mosaic CRS and grid.
Raw rasters, processed overlays and database identifiers are not substitutes
for field observation or an authoritative map.

## Data Modes

The API returns exactly one of:

- `empty`: no scene or alert rows are available.
- `demo`: rows exist and every relevant row is marked `is_demo=true`.
- `processed`: at least one relevant row is real and not marked demo.

The UI shows a global data-mode badge. Demo mode also shows a visible warning.

The same dates are not automatically comparable when tide levels differ by
more than 0.5 m. Such pairs return `compatible=false`, so the dashboard should
not present area differences as a verified change.

## Local Setup

### Prerequisites

- Windows 10/11 PowerShell or Command Prompt
- Python 3.12
- Node.js 20 or compatible npm
- Optional Docker for local PostgreSQL/PostGIS

### Backend

For SQLite test mode:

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

Command Prompt equivalent:

```bat
cd D:\my-projects\halophyte-project\backend
set APP_ENV=test
set DATABASE_URL=sqlite:///./halophyte-test.db
set DEMO_SEED=false
set READ_ONLY=false
set ADMIN_API_KEY=local-admin-key
py -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
```

For the configured Supabase/PostGIS database:

```powershell
cd D:\my-projects\halophyte-project\backend
py -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
```

`DATABASE_URL` and any API settings are read from `backend/.env`. Do not print
or commit `.env` contents.

Interactive API documentation is available at:

- http://127.0.0.1:8002/docs
- http://127.0.0.1:8002/redoc

### Frontend

```powershell
cd D:\my-projects\halophyte-project\frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173.

`frontend/.env.local` may set `VITE_API_BASE_URL`. For local development the
code is configured to use `http://127.0.0.1:8002` so browser access does not
depend on the Vite proxy.

## Demo Data

Demo rows are clearly fake and require `DEMO_SEED=true`:

```powershell
cd D:\my-projects\halophyte-project\backend
$env:APP_ENV="test"
$env:DATABASE_URL="sqlite:///./halophyte-test.db"
$env:DEMO_SEED="true"
py scripts\clear_demo.py
py scripts\seed_demo.py
```

Clear only rows marked demo:

```powershell
cd D:\my-projects\halophyte-project\backend
$env:APP_ENV="test"
$env:DATABASE_URL="sqlite:///./halophyte-test.db"
py scripts\clear_demo.py
```

The demo scripts must never mark fake data as processed real data.

## Migrations and Database Checks

Apply migrations and inspect the configured database:

```powershell
cd D:\my-projects\halophyte-project\backend
py -m scripts.db_check
```

The check prints the PostGIS/PostgreSQL versions, migration status, public
tables and row counts. For local PostgreSQL:

```powershell
cd D:\my-projects\halophyte-project
docker compose up -d
```

Supabase setup details are in `docs/deploy.md`.

## Milestone Pipeline

Run the first real label/mapping/product pipeline:

```powershell
cd D:\my-projects\halophyte-project
py -m pipeline.milestone1
```

It:

- validates the spatial labels;
- rejects nodata/cloud/shadow areas;
- assigns 0.02-degree spatial blocks;
- trains with the validation and training blocks;
- evaluates only test blocks;
- generates masks and overlays;
- writes `scene_summary.csv`;
- writes `docs/results/mapping_results.json`;
- writes `docs/results/mapping_report.md`.

Ingest the generated real products:

```powershell
cd D:\my-projects\halophyte-project
py -m pipeline.store
```

Ingestion is idempotent and removes only rows marked demo.

For Supabase Storage, configure storage credentials when available. Until
storage credentials are configured, overlay URLs may point to the local
FastAPI static folder.

## Sentinel-2 Export

Existing acquisition tooling can export exact-date mosaics:

```powershell
cd D:\my-projects\halophyte-project
py -m pipeline.acquire.full_export --dates 2025-03-08 --confirm
py -m pipeline.acquire.full_export --dates 2025-04-02 --confirm
py -m pipeline.acquire.full_export --dates 2025-04-27 --confirm
```

The script performs a live STAC/DNS preflight and writes normalized mosaics,
manifest records and quality rows. Downloading imagery requires sufficient disk
space and network access.

## API Overview

Primary endpoints:

- `GET /api/health`
- `GET /api/aoi`
- `GET /api/dashboard`
- `GET /api/scenes`
- `GET /api/scenes/{id}`
- `GET /api/map/layers`
- `GET /api/compare`
- `GET /api/changes`
- `GET /api/alerts`
- `GET /api/alerts/{id}`
- `PATCH /api/alerts/{id}`
- `POST /api/alerts/{id}/notes`
- `GET /api/export`
- `GET /api/export/report.pdf`
- `GET /api/evaluation`
- `POST /api/experimental/analysis`

The experimental GeoTIFF endpoint is local and isolated: it does not write to
database tables or change dashboard figures.

## Security

- `READ_ONLY=true` is the public deployment default.
- Alert status and notes require `X-API-Key`.
- The key is compared with `ADMIN_API_KEY` using constant-time comparison.
- CORS uses an explicit origin allowlist.
- Uploads are limited by `MAX_UPLOAD_MB`.
- Experimental uploads are restricted to `.tif` and `.tiff`.
- API responses avoid stack traces and full database URLs.
- `.env`, key, PEM and credential filenames are git-ignored.
- Never commit a database URL, API key, publishable/private credentials or
  service-account JSON.

## Testing

Backend:

```powershell
cd D:\my-projects\halophyte-project\backend
$env:APP_ENV="test"
py -m pytest
```

Frontend:

```powershell
cd D:\my-projects\halophyte-project\frontend
npm run lint
npm test
npm run build
```

GitHub Actions runs backend pytest and frontend lint/test/build on pushes and
pull requests.

## Deployment

Deployment configuration is present for:

- `render.yaml`: Render backend build/start/health settings
- `frontend/vercel.json`: Vercel SPA routing
- `docs/deploy.md`: Supabase enablement, migration, pooler and deployment steps

Production variables use names rather than values:

```text
DATABASE_URL
ADMIN_API_KEY
CORS_ORIGINS
READ_ONLY=true
VITE_API_BASE_URL
```

Render free-tier instances may sleep. Supabase free-tier projects may pause.
Resume or warm services before production health checks or migrations.

## Current Limitations

- Channel geometry and reference skeleton are not complete.
- Tide values are harmonic astronomical estimates in the current milestone.
- The dashboard tide difference threshold is 0.5 m.
- Area differences across incompatible tide dates are not published as change.
- The study area and UI AOI remain Korangi Creek only.
- Spectral mapping quality varies by class, cloud, tide and label coverage.
- Mudflat/bare and other vegetation need more spatially separated labels.
- No Global Mangrove Watch comparison file is present.
- Satellite outputs are decision-support evidence, not confirmed field findings.

## Troubleshooting

If the browser displays `API unavailable` or `timeout`:

1. Confirm backend health at http://127.0.0.1:8002/api/health.
2. Confirm frontend is running at http://127.0.0.1:5173.
3. Inspect port usage:

```powershell
Get-NetTCPConnection -LocalPort 5173,8002 -State Listen
```

4. Hard-refresh with `Ctrl+Shift+R`.
5. Restart both processes if stale uvicorn or Vite listeners remain.

If database startup fails, verify `APP_ENV`, `DATABASE_URL`, PostGIS migration
status and network access to the Supabase pooler.
