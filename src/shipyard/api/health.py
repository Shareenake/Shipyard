"""Health check API router."""

from fastapi import APIRouter

from shipyard.settings import get_settings

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health_check() -> dict[str, str]:
    """Return service health metadata."""
    settings = get_settings()
    return {
        "status": "healthy",
        "application": settings.app_name,
        "environment": settings.environment,
    }
