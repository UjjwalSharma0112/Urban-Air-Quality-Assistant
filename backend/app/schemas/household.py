from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


AqiStandard = Literal["indian_cpcb", "us_epa"]
AgeGroup = Literal["infant", "child", "teen", "adult", "senior"]
WindowDirection = Literal["north", "south", "east", "west", "unknown"]
DeviceType = Literal[
    "air_purifier",
    "kitchen_chimney",
    "ac",
    "exhaust_fan",
    "humidifier",
]


class HouseholdPreferences(BaseModel):
    budget: str = Field(default="moderate", max_length=32)
    language: str = Field(default="en", max_length=16)
    notifications_enabled: bool = True
    typical_outdoor_hours: float = Field(default=2.0, ge=0, le=24)


class HouseholdUpsert(BaseModel):
    location: str = Field(min_length=2, max_length=200)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    aqi_standard: AqiStandard = "indian_cpcb"
    household_size: int = Field(default=1, ge=1, le=30)
    preferences: HouseholdPreferences = Field(default_factory=HouseholdPreferences)


class FamilyMemberRoutine(BaseModel):
    activities: List[str] = Field(default_factory=list)
    outdoor_window: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=300)


class FamilyMemberConsiderations(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=300)


class FamilyMemberCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)
    age_group: AgeGroup = "adult"
    routine: FamilyMemberRoutine = Field(default_factory=FamilyMemberRoutine)
    considerations: FamilyMemberConsiderations = Field(
        default_factory=FamilyMemberConsiderations
    )


class FamilyMemberUpdate(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    age_group: Optional[AgeGroup] = None
    routine: Optional[FamilyMemberRoutine] = None
    considerations: Optional[FamilyMemberConsiderations] = None


class FamilyMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    display_name: str
    age_group: str
    routine_json: Dict[str, Any]
    considerations_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class RoomDetails(BaseModel):
    window_direction: WindowDirection = "unknown"
    has_purifier: bool = False
    has_exhaust: bool = False
    notes: Optional[str] = Field(default=None, max_length=300)


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    room_type: str = Field(default="bedroom", min_length=1, max_length=64)
    details: RoomDetails = Field(default_factory=RoomDetails)


class RoomUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    room_type: Optional[str] = Field(default=None, min_length=1, max_length=64)
    details: Optional[RoomDetails] = None


class RoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    name: str
    room_type: str
    confirmed_details_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class DeviceGuidance(BaseModel):
    recommended_interval_days: Optional[int] = Field(default=None, ge=1, le=1095)
    notes: Optional[str] = Field(default=None, max_length=300)


class DeviceCreate(BaseModel):
    room_id: Optional[str] = None
    device_type: DeviceType
    brand_model: Optional[str] = Field(default=None, max_length=160)
    manufacturer_guidance: DeviceGuidance = Field(default_factory=DeviceGuidance)


class DeviceUpdate(BaseModel):
    room_id: Optional[str] = None
    device_type: Optional[DeviceType] = None
    brand_model: Optional[str] = Field(default=None, max_length=160)
    manufacturer_guidance: Optional[DeviceGuidance] = None


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    room_id: Optional[str]
    device_type: str
    brand_model: Optional[str]
    manufacturer_guidance_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class HouseholdResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_user_id: str
    location: str
    latitude: Optional[float]
    longitude: Optional[float]
    aqi_standard: str
    household_size: int
    preferences_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class OnboardingBundleResponse(BaseModel):
    configured: bool
    household: Optional[HouseholdResponse] = None
    members: List[FamilyMemberResponse] = Field(default_factory=list)


class CitySearchResult(BaseModel):
    name: str
    admin1: Optional[str] = None
    country: Optional[str] = None
    latitude: float
    longitude: float
    display_name: str
