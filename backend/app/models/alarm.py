"""
Alarm = an active or historical fault/event raised against a piece of
equipment, either ingested from a protocol adapter (Phase 3) or logged
manually / by the AI copilot during a diagnosis session.
"""
import enum
import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class AlarmSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class AlarmStatus(str, enum.Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class Alarm(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "alarms"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    equipment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("equipment.id"), index=True)

    code: Mapped[str | None] = mapped_column(String(100), nullable=True)  # e.g. PLC fault code
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    severity: Mapped[AlarmSeverity] = mapped_column(default=AlarmSeverity.WARNING)
    status: Mapped[AlarmStatus] = mapped_column(default=AlarmStatus.ACTIVE)

    ai_diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)
    acknowledged_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
