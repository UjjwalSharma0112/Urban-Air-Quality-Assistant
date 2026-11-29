from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.home import PlantRecord
from app.models.household import Household, Room
from app.schemas.home_scan import PlantRecordCreate, PlantRecordUpdate
from app.services import household_service


def list_records(db: Session, household_id: str) -> List[PlantRecord]:
    return (
        db.query(PlantRecord)
        .filter(PlantRecord.household_id == household_id)
        .order_by(PlantRecord.created_at.asc())
        .all()
    )


def create_record(
    db: Session, household_id: str, payload: PlantRecordCreate
) -> PlantRecord:
    room_id = payload.room_id or None
    if room_id:
        household_service.get_owned_record(db, Room, room_id, household_id, "Room")
    record = PlantRecord(
        household_id=household_id,
        room_id=room_id,
        name=payload.name.strip(),
        species=payload.species.strip() if payload.species else None,
        light_level=payload.light_level,
        last_watered=payload.last_watered,
        next_review=payload.next_review,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_record(
    db: Session,
    household_id: str,
    record_id: str,
    payload: PlantRecordUpdate,
) -> PlantRecord:
    record = household_service.get_owned_record(
        db, PlantRecord, record_id, household_id, "Plant"
    )
    data = payload.model_dump(exclude_unset=True)
    if data.get("room_id"):
        household_service.get_owned_record(
            db, Room, data["room_id"], household_id, "Room"
        )
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    if "species" in data and data["species"] is not None:
        data["species"] = data["species"].strip()
    if "notes" in data and data["notes"] is not None:
        data["notes"] = data["notes"].strip()
    for key, value in data.items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, household_id: str, record_id: str) -> None:
    record = household_service.get_owned_record(
        db, PlantRecord, record_id, household_id, "Plant"
    )
    db.delete(record)
    db.commit()
