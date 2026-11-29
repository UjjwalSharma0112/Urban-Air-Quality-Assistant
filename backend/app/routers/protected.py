from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.auth import UserResponse
from app.services import (
    aqi_service,
    household_service,
    home_scan_service,
    maintenance_service,
    plant_record_service,
)

router = APIRouter(prefix="/api/protected", tags=["protected"])


@router.get("/overview")
def get_protected_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return authenticated household summary and Stage 1 feature readiness."""
    household = household_service.get_household_optional(db, current_user)
    tasks = maintenance_service.list_tasks(db, household.id) if household else []
    snapshot = (
        aqi_service.get_latest_snapshot(db, household.id) if household else None
    )
    scans = home_scan_service.list_scans(db, household.id) if household else []
    plants = plant_record_service.list_records(db, household.id) if household else []
    overdue_count = sum(1 for t in tasks if t.status == "overdue")
    due_count = sum(1 for t in tasks if t.status == "due")
    household_ready = household is not None

    return {
        "authenticated": True,
        "user": UserResponse.model_validate(current_user),
        "household_configured": household is not None,
        "overdue_maintenance_count": overdue_count,
        "due_maintenance_count": due_count,
        "modules": [
            {"key": "onboarding", "label": "Home Setup", "status": "active" if household_ready else "ready_next"},
            {"key": "aqi", "label": "Daily Outdoor Air Quality & Weather", "status": "active" if snapshot else "ready_next"},
            {"key": "rooms", "label": "Home Air Scan", "status": "active" if scans else "ready_next"},
            {"key": "maintenance", "label": "Home Maintenance Tracker", "status": "active" if household_ready else "ready_next"},
            {"key": "plants", "label": "Room & Plant Advisor", "status": "active" if plants else "ready_next"},
            {"key": "masks", "label": "Mask & Respirator Guide", "status": "active"},
            {"key": "daily_plan", "label": "Personalized Daily Plan", "status": "active" if household_ready else "ready_next"},
        ],
    }
