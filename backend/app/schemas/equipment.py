import uuid

from pydantic import BaseModel

from app.models.equipment import EquipmentCategory, EquipmentStatus


class EquipmentCreate(BaseModel):
    name: str
    tag: str
    category: EquipmentCategory
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    site_id: uuid.UUID | None = None
    specs: dict = {}
    notes: str | None = None


class EquipmentOut(BaseModel):
    id: uuid.UUID
    name: str
    tag: str
    category: EquipmentCategory
    status: EquipmentStatus
    health_score: float | None
    manufacturer: str | None
    model_number: str | None

    model_config = {"from_attributes": True}
