from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.mask import MaskAdviceResponse
from app.services import aqi_service, household_service, mask_service

router = APIRouter(prefix="/api/masks", tags=["masks"])


@router.get("/advice", response_model=MaskAdviceResponse)
def get_mask_advice(
    activity: str = Query(default="commute", pattern="^(commute|exercise|errands)$"),
    has_facial_hair: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    snapshot = (
        aqi_service.get_latest_snapshot(db, household.id)
        if household
        else None
    )
    return mask_service.build_mask_guidance(
        snapshot,
        activity=activity,
        has_facial_hair=has_facial_hair,
    )
