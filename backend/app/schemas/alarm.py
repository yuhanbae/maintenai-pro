import uuid

from pydantic import BaseModel

from app.models.alarm import AlarmSeverity


class AlarmCreate(BaseModel):
    equipment_id: uuid.UUID
    code: str | None = None
    message: str
    severity: AlarmSeverity = AlarmSeverity.WARNING
