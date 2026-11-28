from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.aqi import AqiOverviewResponse, AqiStandardUpdate
from app.services import aqi_service, household_service

router = APIRouter(prefix="/api/aqi", tags=["aqi"])


@router.get("/latest", response_model=AqiOverviewResponse)
def get_latest_aqi(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return aqi_service.build_aqi_overview(None, None)
    latest = aqi_service.get_latest_snapshot(db, household.id)
    return aqi_service.build_aqi_overview(household, latest)


@router.post("/refresh", response_model=AqiOverviewResponse)
def refresh_aqi(
    force: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return aqi_service.refresh_aqi_for_household(db, household, force=force)


@router.patch("/standard", response_model=AqiOverviewResponse)
def change_standard(
    payload: AqiStandardUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return aqi_service.switch_aqi_standard(db, household, payload.aqi_standard)
