from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.household import Device, Room
from app.models.maintenance import MaintenanceHistory, MaintenanceTask
from app.schemas.maintenance import (
    MaintenanceDefaultItem,
    MaintenanceTaskCreate,
    MaintenanceTaskUpdate,
)
from app.services.household_service import get_owned_record

# Starting-point intervals only; users can customize every task interval freely.
TASK_DEFAULTS: Dict[str, MaintenanceDefaultItem] = {
    "kitchen_chimney": MaintenanceDefaultItem(
        task_type="kitchen_chimney",
        label="Kitchen chimney / exhaust hood",
        default_interval_days=30,
        guidance="Adjust based on cooking frequency, grease build-up, and manufacturer manual.",
    ),
    "damp_dusting": MaintenanceDefaultItem(
        task_type="damp_dusting",
        label="Damp-cloth dusting",
        default_interval_days=7,
        guidance="Helps remove settled dust without kicking particles back into the air.",
    ),
    "purifier_prefilter": MaintenanceDefaultItem(
        task_type="purifier_prefilter",
        label="Air purifier pre-filter inspection",
        default_interval_days=14,
        guidance="Inspect or vacuum the outer mesh pre-filter per your purifier manual.",
    ),
    "purifier_filter": MaintenanceDefaultItem(
        task_type="purifier_filter",
        label="Air purifier main filter check",
        default_interval_days=180,
        guidance="Follow your purifier model's filter indicator and manufacturer replacement interval.",
    ),
    "curtains": MaintenanceDefaultItem(
        task_type="curtains",
        label="Wash curtains",
        default_interval_days=60,
        guidance="Configurable interval based on dust exposure and open windows.",
    ),
    "carpets": MaintenanceDefaultItem(
        task_type="carpets",
        label="Vacuum or clean carpets & rugs",
        default_interval_days=14,
        guidance="Adjust based on foot traffic, pets, and household dust levels.",
    ),
    "ac_filter": MaintenanceDefaultItem(
        task_type="ac_filter",
        label="Clean AC filters",
        default_interval_days=30,
        guidance="Check and clean removable mesh filters following manufacturer guidance.",
    ),
    "exhaust_fan": MaintenanceDefaultItem(
        task_type="exhaust_fan",
        label="Clean exhaust fan",
        default_interval_days=30,
        guidance="Keep bathroom and kitchen exhaust blades clear of dust and grease.",
    ),
    "humidifier": MaintenanceDefaultItem(
        task_type="humidifier",
        label="Clean humidifier & refresh water",
        default_interval_days=7,
        guidance="Clean tank regularly and replace standing water to prevent microbial growth.",
    ),
    "plant_care": MaintenanceDefaultItem(
        task_type="plant_care",
        label="Plant care check-in",
        default_interval_days=7,
        guidance="Quick light, soil, and watering check; adjust the interval to each plant.",
    ),
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_task_status(next_due_at: datetime, now: Optional[datetime] = None) -> str:
    """Compute overdue / due / upcoming from UTC calendar date comparison."""
    current = _ensure_utc(now or _utcnow()).date()
    due_date = _ensure_utc(next_due_at).date()
    if current > due_date:
        return "overdue"
    if current == due_date:
        return "due"
    return "upcoming"


def run_due_checks(
    db: Session,
    household_id: Optional[str] = None,
    now: Optional[datetime] = None,
) -> int:
    """Idempotently refresh due/overdue statuses for active maintenance tasks."""
    current = _ensure_utc(now or _utcnow())
    query = db.query(MaintenanceTask).filter(MaintenanceTask.is_active.is_(True))
    if household_id:
        query = query.filter(MaintenanceTask.household_id == household_id)

    tasks = query.all()
    updated = 0
    for task in tasks:
        expected_status = compute_task_status(task.next_due_at, current)
        if task.status != expected_status:
            task.status = expected_status
            updated += 1

    if updated:
        db.commit()
    return updated


def list_tasks(
    db: Session,
    household_id: str,
    status_filter: Optional[str] = None,
) -> List[MaintenanceTask]:
    run_due_checks(db, household_id=household_id)
    query = db.query(MaintenanceTask).filter(
        MaintenanceTask.household_id == household_id,
        MaintenanceTask.is_active.is_(True),
    )
    if status_filter:
        query = query.filter(MaintenanceTask.status == status_filter)
    return query.order_by(MaintenanceTask.next_due_at.asc()).all()


def create_task(
    db: Session,
    household_id: str,
    payload: MaintenanceTaskCreate,
) -> MaintenanceTask:
    if payload.room_id:
        get_owned_record(db, Room, payload.room_id, household_id, "Room")
    if payload.device_id:
        get_owned_record(db, Device, payload.device_id, household_id, "Device")

    default_info = TASK_DEFAULTS.get(payload.task_type)
    interval_days = payload.interval_days or (
        default_info.default_interval_days if default_info else 30
    )
    title = (
        payload.title.strip()
        if payload.title
        else (default_info.label if default_info else payload.task_type.replace("_", " ").title())
    )
    last_completed = _ensure_utc(payload.last_completed_at or _utcnow())
    next_due = last_completed + timedelta(days=interval_days)
    task_status = compute_task_status(next_due)

    task = MaintenanceTask(
        household_id=household_id,
        room_id=payload.room_id,
        device_id=payload.device_id,
        task_type=payload.task_type.strip().lower(),
        title=title,
        last_completed_at=last_completed,
        interval_days=interval_days,
        next_due_at=next_due,
        status=task_status,
        notes=payload.notes.strip() if payload.notes else None,
        is_active=True,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(
    db: Session,
    household_id: str,
    task_id: str,
    payload: MaintenanceTaskUpdate,
) -> MaintenanceTask:
    task = get_owned_record(db, MaintenanceTask, task_id, household_id, "Maintenance task")

    if payload.room_id is not None:
        if payload.room_id:
            get_owned_record(db, Room, payload.room_id, household_id, "Room")
            task.room_id = payload.room_id
        else:
            task.room_id = None

    if payload.device_id is not None:
        if payload.device_id:
            get_owned_record(db, Device, payload.device_id, household_id, "Device")
            task.device_id = payload.device_id
        else:
            task.device_id = None

    if payload.title is not None:
        task.title = payload.title.strip()
    if payload.interval_days is not None:
        task.interval_days = payload.interval_days
    if payload.last_completed_at is not None:
        task.last_completed_at = _ensure_utc(payload.last_completed_at)
    if payload.notes is not None:
        task.notes = payload.notes.strip() or None
    if payload.is_active is not None:
        task.is_active = payload.is_active

    task.next_due_at = _ensure_utc(task.last_completed_at) + timedelta(
        days=task.interval_days
    )
    task.status = compute_task_status(task.next_due_at)
    db.commit()
    db.refresh(task)
    return task


def complete_task(
    db: Session,
    household_id: str,
    task_id: str,
    completed_at: Optional[datetime] = None,
    notes: Optional[str] = None,
) -> MaintenanceTask:
    task = get_owned_record(db, MaintenanceTask, task_id, household_id, "Maintenance task")
    when = _ensure_utc(completed_at or _utcnow())

    task.last_completed_at = when
    task.next_due_at = when + timedelta(days=task.interval_days)
    task.status = compute_task_status(task.next_due_at)

    history_entry = MaintenanceHistory(
        task_id=task.id,
        household_id=household_id,
        completed_at=when,
        notes=notes.strip() if notes else None,
    )
    db.add(history_entry)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, household_id: str, task_id: str) -> None:
    task = get_owned_record(db, MaintenanceTask, task_id, household_id, "Maintenance task")
    db.delete(task)
    db.commit()


def list_history(db: Session, household_id: str, limit: int = 50) -> List[MaintenanceHistory]:
    return (
        db.query(MaintenanceHistory)
        .filter(MaintenanceHistory.household_id == household_id)
        .order_by(MaintenanceHistory.completed_at.desc())
        .limit(limit)
        .all()
    )
