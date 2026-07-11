import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.telemetry import Protocol


class ReadingIn(BaseModel):
    equipment_id: uuid.UUID
    tag_name: str
    value: float
    unit: str | None = None
    protocol: Protocol = Protocol.MANUAL
    recorded_at: datetime | None = None  # defaults to now() if omitted


class ReadingBatchIn(BaseModel):
    readings: list[ReadingIn] = Field(..., min_length=1, max_length=1000)


class ReadingOut(BaseModel):
    tag_name: str
    value: float
    unit: str | None
    recorded_at: datetime

    model_config = {"from_attributes": True}


class HealthScoreOut(BaseModel):
    equipment_id: uuid.UUID
    health_score: float
    remaining_useful_life_days: float | None
    status_recommendation: str
    factors: dict
    computed_at: datetime
