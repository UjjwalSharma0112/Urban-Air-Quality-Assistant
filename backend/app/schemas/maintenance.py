from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MaintenanceTaskCreate(BaseModel):
    task_type: str = Field(min_length=1, max_length=64)
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    room_id: Optional[str] = None
    device_id: Optional[str] = None
    interval_days: Optional[int] = Field(default=None, ge=1, le=1095)
    last_completed_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class MaintenanceTaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    room_id: Optional[str] = None
    device_id: Optional[str] = None
    interval_days: Optional[int] = Field(default=None, ge=1, le=1095)
    last_completed_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    is_active: Optional[bool] = None


class MaintenanceCompleteRequest(BaseModel):
    completed_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class MaintenanceSuggestionRequest(BaseModel):
    text: str = Field(min_length=2, max_length=300)


class MaintenanceSuggestion(BaseModel):
    task_type: str
    title: str
    interval_days: int
    notes: Optional[str] = None
    room_id: Optional[str] = None
    device_id: Optional[str] = None
    reason: Optional[str] = None


class MaintenanceSuggestionResponse(BaseModel):
    suggestions: List[MaintenanceSuggestion]
    provider: str
    notice: Optional[str] = None


class MaintenanceTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    room_id: Optional[str]
    device_id: Optional[str]
    task_type: str
    title: str
    last_completed_at: datetime
    interval_days: int
    next_due_at: datetime
    status: str
    notes: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MaintenanceHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    household_id: str
    completed_at: datetime
    notes: Optional[str]
    created_at: datetime


class MaintenanceDefaultItem(BaseModel):
    task_type: str
    label: str
    default_interval_days: int
    guidance: str


class MaintenanceListResponse(BaseModel):
    tasks: List[MaintenanceTaskResponse]
    overdue_count: int
    due_count: int
    upcoming_count: int
