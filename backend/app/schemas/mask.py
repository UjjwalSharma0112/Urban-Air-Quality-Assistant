from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class MaskChecklistItem(BaseModel):
    title: str
    detail: str


class MaskAdviceResponse(BaseModel):
    activity: str
    has_facial_hair: bool
    primary_concern_type: str
    main_pollutant: Optional[str] = None
    aqi_value: Optional[int] = None
    aqi_standard: Optional[str] = None
    aqi_standard_label: Optional[str] = None
    category: Optional[str] = None
    source: Optional[str] = None
    observed_at: Optional[datetime] = None
    headline: str
    summary: str
    recommended_options: List[str]
    fit_and_use_checklist: List[MaskChecklistItem]
    limitations_and_safety: List[str]
    medical_disclaimer: str
