from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.maintenance import (
    MaintenanceCompleteRequest,
    MaintenanceDefaultItem,
    MaintenanceHistoryResponse,
    MaintenanceListResponse,
    MaintenanceSuggestionRequest,
    MaintenanceSuggestionResponse,
    MaintenanceTaskCreate,
    MaintenanceTaskResponse,
    MaintenanceTaskUpdate,
)
from app.services import (
    household_service,
    maintenance_ai_service,
    maintenance_service,
)

router = APIRouter(prefix="/api/maintenance", tags=["maintenance"])


@router.get("/defaults", response_model=List[MaintenanceDefaultItem])
def get_task_defaults(_current_user: User = Depends(get_current_user)):
    """Return configurable starting-point maintenance task presets."""
    return list(maintenance_service.TASK_DEFAULTS.values())


@router.post("/suggest", response_model=MaintenanceSuggestionResponse)
def suggest_maintenance_tasks(
    payload: MaintenanceSuggestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    rooms = household_service.list_rooms(db, household.id)
    devices = household_service.list_devices(db, household.id)
    return maintenance_ai_service.suggest_maintenance_tasks(
        payload.text.strip(), rooms, devices
    )


@router.get("", response_model=MaintenanceListResponse)
def list_maintenance_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return MaintenanceListResponse(
            tasks=[], overdue_count=0, due_count=0, upcoming_count=0
        )

    all_tasks = maintenance_service.list_tasks(db, household.id)
    overdue_count = sum(1 for t in all_tasks if t.status == "overdue")
    due_count = sum(1 for t in all_tasks if t.status == "due")
    upcoming_count = sum(1 for t in all_tasks if t.status == "upcoming")

    filtered = (
        [t for t in all_tasks if t.status == status_filter]
        if status_filter
        else all_tasks
    )
    return MaintenanceListResponse(
        tasks=[MaintenanceTaskResponse.model_validate(t) for t in filtered],
        overdue_count=overdue_count,
        due_count=due_count,
        upcoming_count=upcoming_count,
    )


@router.post("", response_model=MaintenanceTaskResponse, status_code=status.HTTP_201_CREATED)
def add_maintenance_task(
    payload: MaintenanceTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return maintenance_service.create_task(db, household.id, payload)


@router.patch("/{task_id}", response_model=MaintenanceTaskResponse)
def edit_maintenance_task(
    task_id: str,
    payload: MaintenanceTaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    return maintenance_service.update_task(db, household.id, task_id, payload)


@router.post("/{task_id}/complete", response_model=MaintenanceTaskResponse)
def complete_maintenance_task(
    task_id: str,
    payload: Optional[MaintenanceCompleteRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    body = payload or MaintenanceCompleteRequest()
    return maintenance_service.complete_task(
        db,
        household.id,
        task_id,
        completed_at=body.completed_at,
        notes=body.notes,
    )


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_maintenance_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    maintenance_service.delete_task(db, household.id, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/history", response_model=List[MaintenanceHistoryResponse])
def get_maintenance_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return []
    return maintenance_service.list_history(db, household.id)
