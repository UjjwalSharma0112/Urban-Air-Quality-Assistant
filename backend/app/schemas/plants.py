from typing import Optional

from pydantic import BaseModel, Field


class PlantSuggestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=400)


class PlantSuggestionResponse(BaseModel):
    answer: str
    provider: str
    notice: Optional[str] = None
