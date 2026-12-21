from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from fastapi.staticfiles import StaticFiles
from pathlib import Path

try:
    from app.config import settings
    from app.routes import api_router
except ModuleNotFoundError:
    from backend.app.config import settings
    from backend.app.routes import api_router

app = FastAPI(
    title="Halophyte API",
    description="Korangi Creek mangrove and visible tidal-channel monitoring pilot.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.include_router(api_router)

processed_root = Path(__file__).resolve().parents[2] / "data" / "processed"
processed_root.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(processed_root.parent)), name="static")

try:
    from app.db import init_db
except ModuleNotFoundError:
    from backend.app.db import init_db

@app.on_event("startup")
def startup_database():
    init_db()
