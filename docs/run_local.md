# Run locally

Windows PowerShell from the repository root.

## Backend

```powershell
cd backend
Copy-Item .env.example .env
$env:APP_ENV="test"
$env:DATABASE_URL="sqlite:///./halophyte-test.db"
$env:DEMO_SEED="false"
$env:READ_ONLY="false"
$env:ADMIN_API_KEY="local-admin-key"
$env:CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
py -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

## Demo data

```powershell
cd backend
$env:APP_ENV="test"
$env:DATABASE_URL="sqlite:///./halophyte-test.db"
$env:DEMO_SEED="true"
py scripts\clear_demo.py
py scripts\seed_demo.py
py -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

To return to an empty database:

```powershell
py scripts\clear_demo.py
Remove-Item -Force .\halophyte-test.db -ErrorAction SilentlyContinue
```

## Frontend

```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open `http://localhost:5173`.

## Database

Test mode uses SQLite. PostgreSQL/PostGIS mode:

```powershell
cd backend
$env:DATABASE_URL="postgresql://..."
py -m scripts.db_check
```

Apply `backend/migrations/001_base_schema.sql` through the Supabase SQL editor or PostgreSQL client.

## Tests

```powershell
cd backend
$env:APP_ENV="test"
py -m pytest

cd ..\frontend
npm run lint
npm test
npm run build
```
