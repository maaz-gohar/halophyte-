# Deployment

## Supabase

1. Create or resume the project.
2. Open SQL editor and enable PostGIS: `create extension if not exists postgis;`
3. Apply `backend/migrations/001_base_schema.sql`.
4. In Supabase Database settings, copy the Session pooler PostgreSQL URL.
5. Store it only in Render `DATABASE_URL`; never commit it.
6. If the project pauses, resume it before health checks or migrations.

## Render backend

The repository includes `render.yaml`.

- Build: `pip install -r backend/requirements.txt`
- Start: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health: `/api/health`
- Set `CORS_ORIGINS` to the exact Vercel frontend origin.
- Set a strong `ADMIN_API_KEY`.
- Keep `READ_ONLY=true`; set it false only for intentional local writes.
- Free-tier Render services sleep after inactivity. A paid instance or external uptime monitor can keep them warm.

## Vercel frontend

Set `VITE_API_BASE_URL` to the public Render backend origin, for example
`https://halophyte-api.onrender.com`.

In Vercel project settings, add the variable for Production and Preview.
`frontend/vercel.json` provides the SPA fallback.