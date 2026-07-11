from datetime import datetime, timezone

from app.services.report_content import ReportContent
from app.services.report_render import render_pdf, render_xlsx


def _sample_content() -> ReportContent:
    now = datetime.now(timezone.utc)
    return ReportContent(
        title="Weekly Operations Summary",
        generated_at=now,
        start_date=now,
        end_date=now,
        equipment_rows=[
            {"name": "Jack Pump 12", "tag": "JP-012", "category": "pump", "status": "operational", "health_score": 87.0},
            {"name": "Feed Water VFD", "tag": "VFD-201", "category": "vfd", "status": "degraded", "health_score": 62.0},
        ],
        alarm_rows=[
            {
                "equipment": "Feed Water VFD",
                "message": "Overcurrent trip on output stage",
                "severity": "critical",
                "status": "active",
                "created_at": now,
            }
        ],
        narrative="The VFD overcurrent trip correlates with a load spike.\n\nRecommend inspecting the output stage.",
    )


def test_render_pdf_produces_nonempty_bytes():
    pdf_bytes = render_pdf(_sample_content())
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes[:4] == b"%PDF"


def test_render_xlsx_produces_nonempty_bytes():
    xlsx_bytes = render_xlsx(_sample_content())
    assert isinstance(xlsx_bytes, bytes)
    assert len(xlsx_bytes) > 500
    assert xlsx_bytes[:2] == b"PK"  # xlsx is a zip archive


def test_render_pdf_handles_no_alarms():
    content = _sample_content()
    content.alarm_rows = []
    content.narrative = None
    pdf_bytes = render_pdf(content)
    assert pdf_bytes[:4] == b"%PDF"


def test_render_xlsx_handles_no_equipment_or_alarms():
    content = _sample_content()
    content.equipment_rows = []
    content.alarm_rows = []
    xlsx_bytes = render_xlsx(content)
    assert xlsx_bytes[:2] == b"PK"
