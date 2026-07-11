"""
Report routes. POST kicks off async generation (Celery) and returns
immediately with `status: pending`; poll GET or GET the list until
`status: ready`, then GET /{id}/download.
"""
import os

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.report import Report, ReportStatus
from app.models.user import User
from app.schemas.report import ReportCreate, ReportOut

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

_REPORT_TITLES = {
    "daily": "Daily Operations Summary",
    "weekly": "Weekly Operations Summary",
    "monthly": "Monthly Operations Summary",
    "failure": "Failure Report",
    "root_cause_analysis": "Root Cause Analysis",
    "inspection": "Inspection Report",
    "commissioning": "Commissioning Report",
}


@router.get("", response_model=list[ReportOut])
async def list_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Report).where(Report.org_id == current_user.org_id).order_by(Report.created_at.desc())
    )
    return result.scalars().all()


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def create_report(
    payload: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    params = {}
    if payload.start_date:
        params["start_date"] = payload.start_date.isoformat()
    if payload.end_date:
        params["end_date"] = payload.end_date.isoformat()

    report = Report(
        org_id=current_user.org_id,
        requested_by=current_user.id,
        equipment_id=payload.equipment_id,
        report_type=payload.report_type,
        report_format=payload.report_format,
        title=_REPORT_TITLES[payload.report_type.value],
        params=params,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    from app.workers.tasks.report_tasks import generate_report_task

    generate_report_task.delay(str(report.id))

    return report


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _get_owned_report(report_id, current_user, db)
    return report


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _get_owned_report(report_id, current_user, db)
    if report.status != ReportStatus.READY or not report.storage_path or not os.path.exists(report.storage_path):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Report is not ready yet (status: {report.status.value})")

    media_type = (
        "application/pdf"
        if report.report_format.value == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"{report.title.replace(' ', '_')}.{report.report_format.value}"
    return FileResponse(report.storage_path, media_type=media_type, filename=filename)


async def _get_owned_report(report_id: str, current_user: User, db: AsyncSession) -> Report:
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report or report.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return report
