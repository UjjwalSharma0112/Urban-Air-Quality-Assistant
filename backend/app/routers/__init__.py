from app.routers.aqi import router as aqi_router
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.home_scan import router as home_scan_router
from app.routers.plans import router as plans_router
from app.routers.maintenance import router as maintenance_router
from app.routers.masks import router as masks_router
from app.routers.onboarding import router as onboarding_router
from app.routers.plants import router as plants_router
from app.routers.protected import router as protected_router
from app.routers.rooms import router as rooms_router

__all__ = [
    "auth_router",
    "health_router",
    "home_scan_router",
    "protected_router",
    "onboarding_router",
    "rooms_router",
    "aqi_router",
    "maintenance_router",
    "masks_router",
    "plans_router",
    "plants_router",
]
