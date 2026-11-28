from datetime import date as date_type, datetime
from typing import Literal, List, Optional

from pydantic import BaseModel, ConfigDict, Field

DailyPlanPriority = Literal["high", "normal", "low"]
DailyPlanCategory = Literal[
    "air_quality",
    "outdoor_activity",
    "mask_guidance",
    "ventilation",
    "maintenance",
    "household_routine",
]
DailyPlanSource = Literal[
    "live_aqi",
    "saved_profile",
    "maintenance_calendar",
    "user_observation",
    "estimate",
]


class DailyPlanGenerateRequest(BaseModel):
    date: Optional[date_type] = None


class DailyPlanRecommendation(BaseModel):
    category: DailyPlanCategory
    priority: DailyPlanPriority
    action: str = Field(min_length=1, max_length=320)
    reason: str = Field(min_length=1, max_length=320)
    source: DailyPlanSource


class DailyPlanContent(BaseModel):
    summary: str = Field(min_length=1, max_length=500)
    recommendations: List[DailyPlanRecommendation] = Field(default_factory=list, max_length=8)


class DailyPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    plan_date: date_type
    summary: str
    recommendations: List[DailyPlanRecommendation]
    provider: str
    notice: Optional[str]
    stale_notice: Optional[str]
    context_version: Optional[str]
    trigger_reason: str
    created_at: datetime
    updated_at: datetime


class DailyPlanTodayResponse(BaseModel):
    configured: bool
    plan: Optional[DailyPlanResponse]
