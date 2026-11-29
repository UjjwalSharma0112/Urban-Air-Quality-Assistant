from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

LightLevel = Literal["low", "indirect", "bright"]


class RoomObservation(BaseModel):
    label: str
    value: str
    confidence: float = Field(ge=0, le=1)


class HomeScanResponse(BaseModel):
    id: str
    household_id: str
    room_label: str
    observations: List[RoomObservation]
    needs_confirmation: List[str]
    source: str
    image_retained: bool = False
    created_at: datetime


class PlantRecordCreate(BaseModel):
    room_id: Optional[str] = None
    name: str = Field(min_length=1, max_length=120)
    species: Optional[str] = Field(default=None, max_length=120)
    light_level: LightLevel = "indirect"
    last_watered: Optional[date] = None
    next_review: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class PlantRecordUpdate(BaseModel):
    room_id: Optional[str] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    species: Optional[str] = Field(default=None, max_length=120)
    light_level: Optional[LightLevel] = None
    last_watered: Optional[date] = None
    next_review: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class PlantRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    room_id: Optional[str]
    name: str
    species: Optional[str]
    light_level: str
    last_watered: Optional[date]
    next_review: Optional[date]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
