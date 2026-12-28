"""Application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from shipyard.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application startup and shutdown.

    Later we will initialize:
    - Database connections
    - GitHub clients
    - Agent services
    """
    settings = get_settings()

    print(f"Starting {settings.app_name}...")

    yield

    print(f"Shutting down {settings.app_name}...")


def create_app() -> FastAPI:
    """
    Application factory.

    Creates and configures the FastAPI application.
    """
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description="Multi-agent DevOps system for GitHub",
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )

    @application.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy",
            "application": settings.app_name,
            "environment": settings.environment,
        }

    return application


# ASGI application instance
app = create_app()
