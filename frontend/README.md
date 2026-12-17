# Halophyte

Halophyte is a student pilot dashboard concept for reviewing possible mangrove and
visible tidal-channel changes in Korangi Creek, Karachi.

> **Prototype status:** dashboard figures, map shapes, dates, locations, and alerts
> are illustrative sample data. The project does not yet process Sentinel-2 scenes,
> detect real environmental changes, or provide verified field alerts.

## Run the frontend

From `D:\my-projects\halophyte`:

```powershell
npm install
npm run dev
```

The Vite server runs at `http://localhost:5173`.

## Run the backend

The API is intentionally kept outside the frontend project at
`D:\my-projects\halophyte-backend`.

From that folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The frontend proxies `/api` requests to the local backend. If the API is stopped,
the dashboard explicitly switches to the same illustrative sample data and shows
a sample-mode notice.

### API routes

- `GET /api/health` — service status and data mode
- `GET /api/dashboard` — dashboard metrics and sample alerts
- `GET /api/alerts/{alert_id}` — sample alert detail; unknown IDs return 404
- `http://127.0.0.1:8000/docs` — interactive API documentation

## Current functionality

- Responsive monitoring overview and an illustrative Korangi Creek map.
- Toggleable mangrove, channel, and alert overlays.
- Selectable sample alerts with dates, evidence notes, and confidence labels.
- CSV export for the sample alert queue.
- API connection status and an explicit fallback notice when the backend is offline.

The next implementation milestone is to replace sample values with documented,
quality-checked satellite observations and reference data, then validate any
change-detection results before presenting them as findings.
