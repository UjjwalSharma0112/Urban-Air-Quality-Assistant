from typing import List

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.household import (
    CitySearchResult,
    FamilyMemberCreate,
    FamilyMemberResponse,
    FamilyMemberUpdate,
    HouseholdResponse,
    HouseholdUpsert,
    OnboardingBundleResponse,
)
from app.services import household_service

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


@router.get("/cities", response_model=List[CitySearchResult])
def search_cities(
    q: str = Query(..., min_length=2, max_length=100),
    _current_user: User = Depends(get_current_user),
):
    """Search cities using Open-Meteo geocoding."""
    return household_service.search_cities(q)


@router.get("/profile", response_model=OnboardingBundleResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return OnboardingBundleResponse(configured=False)
    members = household_service.list_members(db, household.id)
    return OnboardingBundleResponse(
        configured=True,
        household=HouseholdResponse.model_validate(household),
        members=[FamilyMemberResponse.model_validate(m) for m in members],
    )


@router.put("/profile", response_model=HouseholdResponse)
def save_profile(
    payload: HouseholdUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return household_service.upsert_household(db, current_user, payload)


@router.post(
    "/members",
    response_model=FamilyMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    payload: FamilyMemberCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.create_member(db, household.id, payload)


@router.patch("/members/{member_id}", response_model=FamilyMemberResponse)
def edit_member(
    member_id: str,
    payload: FamilyMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.update_member(db, household.id, member_id, payload)


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    member_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    household_service.delete_member(db, household.id, member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
