from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AqiStandardUpdate(BaseModel):
    aqi_standard: Literal["indian_cpcb", "us_epa"]


class AqiSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    household_id: str
    aqi_value: int
    aqi_standard: str
    category: str
    main_pollutant: str
    pollutants_json: Dict[str, Any]
    weather_json: Dict[str, Any]
    forecast_json: List[Dict[str, Any]]
    source: str
    observed_at: datetime
    fetched_at: datetime
    change_from_previous: Optional[int]
    is_material_change: bool


class BestOutdoorWindow(BaseModel):
    start_time: str
    end_time: str
    estimated_aqi: int
    category: str


class AqiOverviewResponse(BaseModel):
    configured: bool
    location: Optional[str] = None
    aqi_standard: str
    aqi_standard_label: str
    explanation: Optional[str] = None
    best_outdoor_windows: List[BestOutdoorWindow] = Field(default_factory=list)
    snapshot: Optional[AqiSnapshotResponse] = None
    stale_notice: Optional[str] = None
