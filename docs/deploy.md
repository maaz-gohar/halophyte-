# Deployment

## Backend

Deploy `backend/` with Render using `render.yaml`. Set:

- `CORS_ORIGINS` to the frontend origin
- `DATABASE_URL` to the Supabase/PostgreSQL connection string
- `DATA_MODE=demo` until real pipeline records exist

Start command:

```text
cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Health check: `/api/health`.

## Frontend

Deploy `frontend/` on Vercel. Replace `REPLACE_WITH_API_HOST` in
`frontend/vercel.json` with the public API host. Keep `/api` rewrites for
same-origin browser requests.

## Database

Run `backend/migrations/001_base_schema.sql` in the PostgreSQL/PostGIS database.
Do not enable `DATA_MODE=processed` until scene, change and alert records are
actually backed by pipeline output.