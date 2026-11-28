import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.jobs import maintenance_polling_loop
from app.middleware.auth_middleware import AuthMiddleware
from app.routers import (
    aqi_router,
    auth_router,
    health_router,
    maintenance_router,
    masks_router,
    onboarding_router,
    plans_router,
    plants_router,
    protected_router,
    rooms_router,
)
from app.seed import ensure_demo_data

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and run lightweight maintenance polling loop."""
    settings = get_settings()
    logger.info("Database: %s", settings.resolved_database_url)
    logger.info(
        "Gemini configured: %s (model %s)",
        bool((settings.GEMINI_API_KEY or "").strip()),
        settings.GEMINI_MODEL,
    )
    ensure_demo_data()
    poll_task = asyncio.create_task(maintenance_polling_loop())
    try:
        yield
    finally:
        poll_task.cancel()
        try:
            await poll_task
        except asyncio.CancelledError:
            pass


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        lifespan=lifespan,
    )

    # Register AuthMiddleware first so CORSMiddleware wraps it as the outermost layer
    # and ensures CORS headers are attached even to 401 responses.
    app.add_middleware(AuthMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(protected_router)
    app.include_router(onboarding_router)
    app.include_router(rooms_router)
    app.include_router(aqi_router)
    app.include_router(maintenance_router)
    app.include_router(masks_router)
    app.include_router(plans_router)
    app.include_router(plants_router)

    @app.get("/")
    def root():
        return {"name": settings.APP_NAME, "status": "running", "docs": "/docs"}

    return app


app = create_app()
