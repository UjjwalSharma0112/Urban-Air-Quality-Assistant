from typing import List

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.household import (
    DeviceCreate,
    DeviceResponse,
    DeviceUpdate,
    RoomCreate,
    RoomResponse,
    RoomUpdate,
)
from app.services import household_service

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


@router.get("", response_model=List[RoomResponse])
def list_rooms(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return []
    return household_service.list_rooms(db, household.id)


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
def add_room(
    payload: RoomCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.create_room(db, household.id, payload)


@router.patch("/{room_id}", response_model=RoomResponse)
def edit_room(
    room_id: str,
    payload: RoomUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.update_room(db, household.id, room_id, payload)


@router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_room(
    room_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    household_service.delete_room(db, household.id, room_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/devices", response_model=List[DeviceResponse])
def list_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return []
    return household_service.list_devices(db, household.id)


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def add_device(
    payload: DeviceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.create_device(db, household.id, payload)


@router.patch("/devices/{device_id}", response_model=DeviceResponse)
def edit_device(
    device_id: str,
    payload: DeviceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return household_service.update_device(db, household.id, device_id, payload)


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_device(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    household_service.delete_device(db, household.id, device_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
