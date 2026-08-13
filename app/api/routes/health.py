from fastapi import APIRouter

from app.core.config import get_settings
from app.db.database import database_backend_name

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health check")
async def health_check():
    """Simple liveness check. Also reports which database backend is
    active (mongodb vs the in-memory dev mock) - handy when debugging
    'why isn't my data persisting across restarts'."""
    settings = get_settings()
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "database_backend": database_backend_name(),
    }
