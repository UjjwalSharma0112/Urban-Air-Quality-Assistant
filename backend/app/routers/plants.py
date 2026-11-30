from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.plants import PlantSuggestionRequest, PlantSuggestionResponse
from app.services import aqi_service, household_service, plant_ai_service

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
