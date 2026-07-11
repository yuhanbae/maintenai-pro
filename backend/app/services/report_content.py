"""
Assembles the data a report needs before rendering. Kept separate from
rendering (`report_render.py`) so the same content dict can drive either a
PDF or an Excel export without duplicating queries.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alarm import Alarm
from app.models.equipment import Equipment
from app.models.report import ReportType
from app.services.ai_service import get_ai_provider

_DEFAULT_RANGE_DAYS = {
    ReportType.DAILY: 1,
    ReportType.WEEKLY: 7,
    ReportType.MONTHLY: 30,
    ReportType.FAILURE: 30,
    ReportType.ROOT_CAUSE_ANALYSIS: 30,
    ReportType.INSPECTION: 30,
    ReportType.COMMISSIONING: 30,
}


@dataclass
class ReportContent:
    title: str
    generated_at: datetime
    start_date: datetime
    end_date: datetime
    equipment_rows: list[dict] = field(default_factory=list)
    alarm_rows: list[dict] = field(default_factory=list)
    narrative: str | None = None


async def build_report_content(
    db: AsyncSession,
    org_id,
    report_type: ReportType,
    title: str,
    equipment_id=None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> ReportContent:
    end_date = end_date or datetime.now(timezone.utc)
    start_date = start_date or (end_date - timedelta(days=_DEFAULT_RANGE_DAYS[report_type]))

    equipment_query = select(Equipment).where(Equipment.org_id == org_id)
    if equipment_id:
        equipment_query = equipment_query.where(Equipment.id == equipment_id)
    equipment_list = (await db.execute(equipment_query)).scalars().all()

    alarm_query = select(Alarm).where(
        Alarm.org_id == org_id, Alarm.created_at >= start_date, Alarm.created_at <= end_date
    )
    if equipment_id:
        alarm_query = alarm_query.where(Alarm.equipment_id == equipment_id)
    alarms = (await db.execute(alarm_query.order_by(Alarm.created_at.desc()))).scalars().all()

    equipment_by_id = {e.id: e for e in equipment_list}

    equipment_rows = [
        {
            "name": e.name,
            "tag": e.tag,
            "category": e.category.value,
            "status": e.status.value,
            "health_score": e.health_score,
        }
        for e in equipment_list
    ]
    alarm_rows = [
        {
            "equipment": equipment_by_id.get(a.equipment_id).name if a.equipment_id in equipment_by_id else "—",
            "message": a.message,
            "severity": a.severity.value,
            "status": a.status.value,
            "created_at": a.created_at,
        }
        for a in alarms
    ]

    narrative = None
    if report_type in (ReportType.ROOT_CAUSE_ANALYSIS, ReportType.FAILURE):
        narrative = await _draft_narrative(report_type, equipment_rows, alarm_rows)

    return ReportContent(
        title=title,
        generated_at=datetime.now(timezone.utc),
        start_date=start_date,
        end_date=end_date,
        equipment_rows=equipment_rows,
        alarm_rows=alarm_rows,
        narrative=narrative,
    )


async def _draft_narrative(report_type: ReportType, equipment_rows: list[dict], alarm_rows: list[dict]) -> str:
    """
    Uses the AI provider to draft the narrative analysis section. Runs as a
    single-turn call with no conversation history — reports are generated
    documents, not chat threads, so they shouldn't carry chat memory. If the
    AI call fails (e.g. no API key configured), the report still generates
    with a plain notice instead of blocking on prose the numbers don't
    strictly need.
    """
    if not alarm_rows:
        return "No alarms were recorded in this period; no root cause analysis narrative was generated."

    kind = "root cause analysis" if report_type == ReportType.ROOT_CAUSE_ANALYSIS else "failure summary"
    prompt = (
        f"Write a concise {kind} narrative (3-5 short paragraphs, no headers) for an industrial "
        f"maintenance report, based on this alarm history:\n\n"
        f"{alarm_rows}\n\n"
        f"Equipment context:\n{equipment_rows}\n\n"
        "Focus on likely causes, patterns across recurring alarms, and concrete recommended "
        "actions. Do not fabricate specific part numbers or measurements not present above."
    )
    try:
        provider = get_ai_provider()
        return await provider.chat(message=prompt, history=[])
    except Exception as exc:
        return f"[AI narrative generation unavailable: {exc}. Raw data tables below are unaffected.]"
