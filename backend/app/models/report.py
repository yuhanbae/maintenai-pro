"""
Report = a generated PDF/Excel document. Generation is async (Celery task,
`workers/tasks/report_tasks.py`) — creating a Report row returns immediately
with `status: pending`, matching the same pattern as document indexing.
"""
import enum
import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class ReportType(str, enum.Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    FAILURE = "failure"
    ROOT_CAUSE_ANALYSIS = "root_cause_analysis"
    INSPECTION = "inspection"
    COMMISSIONING = "commissioning"


class ReportFormat(str, enum.Enum):
    PDF = "pdf"
    XLSX = "xlsx"


class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"


class Report(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "reports"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    equipment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("equipment.id"), nullable=True)

    report_type: Mapped[ReportType] = mapped_column(nullable=False)
    report_format: Mapped[ReportFormat] = mapped_column(default=ReportFormat.PDF)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ReportStatus] = mapped_column(default=ReportStatus.PENDING)

    # date range + any other generation params (e.g. alarm severity filter)
    params: Mapped[dict] = mapped_column(JSONB, default=dict)
    storage_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(1000), nullable=True)
