from typing import List, Optional, Type, TypeVar

import requests
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.household import Device, FamilyMember, Household, Room
from app.models.user import User
from app.schemas.household import (
    CitySearchResult,
    DeviceCreate,
    DeviceUpdate,
    FamilyMemberCreate,
    FamilyMemberUpdate,
    HouseholdUpsert,
    RoomCreate,
    RoomUpdate,
)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
T = TypeVar("T")


def get_household_optional(db: Session, user: User) -> Optional[Household]:
    """Return the user's household profile if configured, else None."""
    return db.query(Household).filter(Household.owner_user_id == user.id).first()


def require_household(db: Session, user: User) -> Household:
    """Return the user's household or raise 404 if onboarding is not completed."""
    household = get_household_optional(db, user)
    if not household:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Please save your household profile first.",
        )
    return household


def get_owned_record(
    db: Session,
    model: Type[T],
    record_id: str,
    household_id: str,
    label: str = "Record",
) -> T:
    """Fetch a household-scoped record and enforce ownership."""
    row = (
        db.query(model)
        .filter(model.id == record_id, model.household_id == household_id)  # type: ignore[attr-defined]
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} not found.",
        )
    return row


def upsert_household(db: Session, user: User, payload: HouseholdUpsert) -> Household:
    """Create or update the household profile owned by the current user."""
    lat = payload.latitude
    lon = payload.longitude
    location_name = payload.location.strip()

    if lat is None or lon is None:
        matches = search_cities(location_name, limit=1)
        if matches:
            lat = matches[0].latitude
            lon = matches[0].longitude
            location_name = matches[0].display_name

    household = get_household_optional(db, user)
    if household:
        household.location = location_name
        household.latitude = lat
        household.longitude = lon
        household.aqi_standard = payload.aqi_standard
        household.household_size = payload.household_size
        household.preferences_json = payload.preferences.model_dump()
    else:
        household = Household(
            owner_user_id=user.id,
            location=location_name,
            latitude=lat,
            longitude=lon,
            aqi_standard=payload.aqi_standard,
            household_size=payload.household_size,
            preferences_json=payload.preferences.model_dump(),
        )
        db.add(household)

    db.commit()
    db.refresh(household)
    return household


def search_cities(query: str, limit: int = 6) -> List[CitySearchResult]:
    """Search cities using Open-Meteo Geocoding API with safe failure handling."""
    q = query.strip()
    if len(q) < 2:
        return []
    try:
        res = requests.get(
            GEOCODING_URL,
            params={"name": q, "count": limit, "language": "en", "format": "json"},
            timeout=6,
        )
        res.raise_for_status()
        items = res.json().get("results") or []
    except Exception:
        return []

    results: List[CitySearchResult] = []
    for item in items:
        name = item.get("name")
        lat = item.get("latitude")
        lon = item.get("longitude")
        if name is None or lat is None or lon is None:
            continue
        admin1 = item.get("admin1")
        country = item.get("country")
        parts = [p for p in (name, admin1, country) if p]
        results.append(
            CitySearchResult(
                name=name,
                admin1=admin1,
                country=country,
                latitude=float(lat),
                longitude=float(lon),
                display_name=", ".join(parts),
            )
        )
    return results


def list_members(db: Session, household_id: str) -> List[FamilyMember]:
    return (
        db.query(FamilyMember)
        .filter(FamilyMember.household_id == household_id)
        .order_by(FamilyMember.created_at.asc())
        .all()
    )


def create_member(
    db: Session, household_id: str, payload: FamilyMemberCreate
) -> FamilyMember:
    member = FamilyMember(
        household_id=household_id,
        display_name=payload.display_name.strip(),
        age_group=payload.age_group,
        routine_json=payload.routine.model_dump(),
        considerations_json=payload.considerations.model_dump(),
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def update_member(
    db: Session, household_id: str, member_id: str, payload: FamilyMemberUpdate
) -> FamilyMember:
    member = get_owned_record(db, FamilyMember, member_id, household_id, "Family member")
    if payload.display_name is not None:
        member.display_name = payload.display_name.strip()
    if payload.age_group is not None:
        member.age_group = payload.age_group
    if payload.routine is not None:
        member.routine_json = payload.routine.model_dump()
    if payload.considerations is not None:
        member.considerations_json = payload.considerations.model_dump()
    db.commit()
    db.refresh(member)
    return member


def delete_member(db: Session, household_id: str, member_id: str) -> None:
    member = get_owned_record(db, FamilyMember, member_id, household_id, "Family member")
    db.delete(member)
    db.commit()


def list_rooms(db: Session, household_id: str) -> List[Room]:
    return (
        db.query(Room)
        .filter(Room.household_id == household_id)
        .order_by(Room.created_at.asc())
        .all()
    )


def create_room(db: Session, household_id: str, payload: RoomCreate) -> Room:
    room = Room(
        household_id=household_id,
        name=payload.name.strip(),
        room_type=payload.room_type.strip().lower(),
        confirmed_details_json=payload.details.model_dump(),
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


def update_room(
    db: Session, household_id: str, room_id: str, payload: RoomUpdate
) -> Room:
    room = get_owned_record(db, Room, room_id, household_id, "Room")
    if payload.name is not None:
        room.name = payload.name.strip()
    if payload.room_type is not None:
        room.room_type = payload.room_type.strip().lower()
    if payload.details is not None:
        room.confirmed_details_json = payload.details.model_dump()
    db.commit()
    db.refresh(room)
    return room


def delete_room(db: Session, household_id: str, room_id: str) -> None:
    room = get_owned_record(db, Room, room_id, household_id, "Room")
    db.delete(room)
    db.commit()


def list_devices(db: Session, household_id: str) -> List[Device]:
    return (
        db.query(Device)
        .filter(Device.household_id == household_id)
        .order_by(Device.created_at.asc())
        .all()
    )


def create_device(db: Session, household_id: str, payload: DeviceCreate) -> Device:
    if payload.room_id:
        get_owned_record(db, Room, payload.room_id, household_id, "Room")
    device = Device(
        household_id=household_id,
        room_id=payload.room_id,
        device_type=payload.device_type,
        brand_model=payload.brand_model.strip() if payload.brand_model else None,
        manufacturer_guidance_json=payload.manufacturer_guidance.model_dump(),
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


def update_device(
    db: Session, household_id: str, device_id: str, payload: DeviceUpdate
) -> Device:
    device = get_owned_record(db, Device, device_id, household_id, "Device")
    if payload.room_id is not None:
        if payload.room_id:
            get_owned_record(db, Room, payload.room_id, household_id, "Room")
            device.room_id = payload.room_id
        else:
            device.room_id = None
    if payload.device_type is not None:
        device.device_type = payload.device_type
    if payload.brand_model is not None:
        device.brand_model = payload.brand_model.strip() or None
    if payload.manufacturer_guidance is not None:
        device.manufacturer_guidance_json = payload.manufacturer_guidance.model_dump()
    db.commit()
    db.refresh(device)
    return device


def delete_device(db: Session, household_id: str, device_id: str) -> None:
    device = get_owned_record(db, Device, device_id, household_id, "Device")
    db.delete(device)
    db.commit()
