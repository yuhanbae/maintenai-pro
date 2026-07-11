"""
Equipment = any managed industrial asset (motor, pump, PLC, HMI, VFD, sensor,
MCC panel, transformer, generator, water-treatment unit, etc). Kept generic
with a `category` + free-form `specs` JSON so new asset types don't require
schema migrations.
"""
import enum
import uuid

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class EquipmentCategory(str, enum.Enum):
    MOTOR = "motor"
    PUMP = "pump"
    COMPRESSOR = "compressor"
    PLC = "plc"
    HMI = "hmi"
    VFD = "vfd"
    SENSOR = "sensor"
    MCC_PANEL = "mcc_panel"
    TRANSFORMER = "transformer"
    GENERATOR = "generator"
    WATER_TREATMENT = "water_treatment"
    OTHER = "other"


class EquipmentStatus(str, enum.Enum):
    OPERATIONAL = "operational"
    DEGRADED = "degraded"
    DOWN = "down"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"


class Equipment(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "equipment"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("sites.id"), nullable=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tag: Mapped[str] = mapped_column(String(100), index=True)  # e.g. "PMP-101"
    category: Mapped[EquipmentCategory] = mapped_column()
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model_number: Mapped[str | None] = mapped_column(String(255), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(255), nullable=True)
    install_date: Mapped[str | None] = mapped_column(String(50), nullable=True)

    status: Mapped[EquipmentStatus] = mapped_column(default=EquipmentStatus.OPERATIONAL)
    health_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0-100, Phase 3
    remaining_useful_life_days: Mapped[float | None] = mapped_column(Float, nullable=True)  # Phase 3

    specs: Mapped[dict] = mapped_column(JSONB, default=dict)  # e.g. {"hp": 50, "voltage": 480}
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Site(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "sites"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(500), nullable=True)
