from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    allow_cloud_images: bool = False
    language: Literal["en", "fr"] = "en"
    scope: Literal["auto", "current", "memory"] = "auto"
    session_id: UUID | None = None


class AlertRequest(BaseModel):
    enabled: bool = False
    language: Literal["en", "fr"] = "en"
    audio: bool = False
