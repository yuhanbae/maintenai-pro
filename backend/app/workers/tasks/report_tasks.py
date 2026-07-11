"""
Report generation, run as a Celery task so the request that kicks it off
returns immediately — narrative generation (an AI call) plus PDF/Excel
rendering can take a few seconds, which shouldn't block the HTTP response.
"""
import asyncio
import os
import uuid
from datetime import datetime

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.report import Report, ReportFormat, ReportStatus
from app.services.report_content import build_report_content
from app.services.report_render import render_pdf, render_xlsx
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.generate_report", bind=True, max_retries=1)
def generate_report_task(self, report_id: str) -> dict:
    try:
        return asyncio.run(_generate(report_id))
    except Exception as exc:
        asyncio.run(_mark_failed(report_id, str(exc)))
        raise self.retry(exc=exc, countdown=20) from exc


async def _generate(report_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Report).where(Report.id == uuid.UUID(report_id)))
        report = result.scalar_one_or_none()
        if not report:
            return {"status": "not_found"}

        report.status = ReportStatus.GENERATING
        await db.commit()

        start_date = datetime.fromisoformat(report.params["start_date"]) if report.params.get("start_date") else None
        end_date = datetime.fromisoformat(report.params["end_date"]) if report.params.get("end_date") else None

        content = await build_report_content(
            db=db,
            org_id=report.org_id,
            report_type=report.report_type,
            title=report.title,
            equipment_id=report.equipment_id,
            start_date=start_date,
            end_date=end_date,
        )

        file_bytes = render_pdf(content) if report.report_format == ReportFormat.PDF else render_xlsx(content)
        ext = "pdf" if report.report_format == ReportFormat.PDF else "xlsx"

        org_dir = os.path.join(settings.UPLOAD_DIR, "reports", str(report.org_id))
        os.makedirs(org_dir, exist_ok=True)
        storage_path = os.path.join(org_dir, f"{report.id}.{ext}")
        with open(storage_path, "wb") as f:
            f.write(file_bytes)

        report.storage_path = storage_path
        report.status = ReportStatus.READY
        await db.commit()

        return {"status": "ready", "storage_path": storage_path}


async def _mark_failed(report_id: str, error_message: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Report).where(Report.id == uuid.UUID(report_id)))
        report = result.scalar_one_or_none()
        if report:
            report.status = ReportStatus.FAILED
            report.error_message = error_message[:1000]
            await db.commit()
