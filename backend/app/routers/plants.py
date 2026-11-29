from typing import List

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.home_scan import (
    PlantRecordCreate,
    PlantRecordResponse,
    PlantRecordUpdate,
)
from app.schemas.plants import PlantSuggestionRequest, PlantSuggestionResponse
from app.services import (
    aqi_service,
    household_service,
    plant_ai_service,
    plant_record_service,
)

router = APIRouter(prefix="/api/plants", tags=["plants"])


@router.post("/suggest", response_model=PlantSuggestionResponse)
def suggest_plant_care(
    payload: PlantSuggestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    rooms = household_service.list_rooms(db, household.id)
    devices = household_service.list_devices(db, household.id)
    snapshot = aqi_service.get_latest_snapshot(db, household.id)
    return plant_ai_service.suggest_plant_care(
        payload.question.strip(), household, rooms, devices, snapshot
    )


@router.get("/records", response_model=List[PlantRecordResponse])
def list_plant_records(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return []
    return plant_record_service.list_records(db, household.id)


@router.post(
    "/records",
    response_model=PlantRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_plant_record(
    payload: PlantRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return plant_record_service.create_record(db, household.id, payload)


@router.patch("/records/{record_id}", response_model=PlantRecordResponse)
def edit_plant_record(
    record_id: str,
    payload: PlantRecordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return plant_record_service.update_record(db, household.id, record_id, payload)


@router.delete("/records/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_plant_record(
    record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    plant_record_service.delete_record(db, household.id, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
