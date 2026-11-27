from fastapi import APIRouter, Depends

from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/api/protected", tags=["protected"])


@router.get("/overview")
def get_protected_overview(current_user: User = Depends(get_current_user)):
    """Starter protected endpoint verifying authenticated access for future BreatheWise modules."""
    return {
        "authenticated": True,
        "user": UserResponse.model_validate(current_user),
        "modules": [
            {"key": "onboarding", "label": "Home Setup", "status": "ready_next"},
            {"key": "aqi", "label": "Daily Outdoor Air Quality & Weather", "status": "planned"},
            {"key": "rooms", "label": "Home Air Scan", "status": "planned"},
            {"key": "maintenance", "label": "Home Maintenance Tracker", "status": "planned"},
            {"key": "plants", "label": "Room & Plant Advisor", "status": "planned"},
            {"key": "daily_plan", "label": "Personalized Daily Plan", "status": "planned"},
        ],
    }
