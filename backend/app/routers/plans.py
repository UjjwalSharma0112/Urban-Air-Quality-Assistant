from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.daily_plan import (
    DailyPlanGenerateRequest,
    DailyPlanResponse,
    DailyPlanTodayResponse,
)
from app.services import daily_plan_service, household_service

router = APIRouter(prefix="/api/plans", tags=["plans"])


def _plan_date(value: Optional[date]) -> date:
    return value or datetime.now(timezone.utc).date()


@router.get("/today", response_model=DailyPlanTodayResponse)
def get_today_plan(
    date: Optional[date] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return DailyPlanTodayResponse(configured=False, plan=None)

    return DailyPlanTodayResponse(
        configured=True,
        plan=daily_plan_service.get_current_plan(db, household, _plan_date(date)),
    )


@router.post("/generate", response_model=DailyPlanResponse)
def generate_plan(
    payload: Optional[DailyPlanGenerateRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    requested_date = payload.date if payload else None
    return daily_plan_service.generate_daily_plan(
        db, household, _plan_date(requested_date)
    )
