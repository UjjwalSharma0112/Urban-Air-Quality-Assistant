from typing import Optional

from pydantic import BaseModel, Field


class PlantSuggestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=400)


class PlantTaskSuggestion(BaseModel):
    task_type: str
    title: str
    interval_days: int
    notes: str


class PlantSuggestionResponse(BaseModel):
    answer: str
    provider: str
    notice: Optional[str] = None
    task_suggestion: Optional[PlantTaskSuggestion] = None
