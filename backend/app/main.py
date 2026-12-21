from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
    allow_headers=["*"],
)
app.include_router(api_router)

# The legacy upload implementation remains available while its band handling
# is replaced in a later pipeline phase.
try:
    try:
        from app.legacy_main import app as legacy_app
    except ModuleNotFoundError:
        from backend.app.legacy_main import app as legacy_app

    for route in legacy_app.router.routes:
        if getattr(route, "path", "").startswith("/api/analysis"):
            app.router.routes.append(route)
except Exception:
    pass
