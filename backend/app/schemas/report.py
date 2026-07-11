import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.report import ReportFormat, ReportStatus, ReportType


class ReportCreate(BaseModel):
    report_type: ReportType
    report_format: ReportFormat = ReportFormat.PDF
    equipment_id: uuid.UUID | None = None
    start_date: datetime | None = None  # defaults applied per report_type if omitted
    end_date: datetime | None = None


class ReportOut(BaseModel):
    id: uuid.UUID
    title: str
    report_type: ReportType
    report_format: ReportFormat
    status: ReportStatus
    equipment_id: uuid.UUID | None
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
