from fastapi import APIRouter

from app.routes.dashboard import router as dashboard_router
from app.routes.data import router as data_router

api_router = APIRouter()
api_router.include_router(dashboard_router)
api_router.include_router(data_router)
