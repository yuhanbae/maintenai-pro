"""
Telemetry layer: `SensorReading` is the normalized time-series fact table
that every protocol adapter (MQTT/Modbus/OPC UA/S7) and manual entry writes
into. `TagMapping` configures how a raw protocol tag/register maps onto a
piece of equipment's normalized reading — this is what lets the predictive
maintenance module and dashboards stay protocol-agnostic.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Protocol(str, enum.Enum):
    MQTT = "mqtt"
    MODBUS_TCP = "modbus_tcp"
    OPC_UA = "opc_ua"
    S7 = "s7"
    BACNET = "bacnet"
    MANUAL = "manual"
    REST = "rest"


class SensorReading(UUIDPKMixin, Base):
    """
    Deliberately has no `updated_at` (append-only fact table) and no
    TimestampMixin — `recorded_at` is the time that matters, and one
    equipment/tag pair can have very high write volume.
    """
    __tablename__ = "sensor_readings"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    equipment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("equipment.id"), index=True)
    tag_name: Mapped[str] = mapped_column(String(100), index=True)  # e.g. "vibration_mm_s", "motor_current_a"
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    protocol: Mapped[Protocol] = mapped_column(default=Protocol.MANUAL)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class TagMapping(UUIDPKMixin, TimestampMixin, Base):
    """
    One row per protocol tag/register that should be polled and written
    into `sensor_readings`. `connection` holds protocol-specific config
    (broker URL + topic for MQTT; host/port/unit_id/register for Modbus;
    endpoint URL + node ID for OPC UA; IP/rack/slot/DB for S7).
    """
    __tablename__ = "tag_mappings"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    equipment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("equipment.id"), index=True)
    protocol: Mapped[Protocol] = mapped_column(nullable=False)
    tag_name: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    connection: Mapped[dict] = mapped_column(JSONB, default=dict)
    scale: Mapped[float] = mapped_column(Float, default=1.0)
    offset: Mapped[float] = mapped_column(Float, default=0.0)
    poll_interval_seconds: Mapped[int] = mapped_column(default=30)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
