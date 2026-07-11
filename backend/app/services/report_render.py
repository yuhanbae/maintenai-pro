"""
Pure rendering functions: `ReportContent` in, file bytes out. No DB or AI
calls here — keeps rendering testable without mocking the whole pipeline.
"""
import io

from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.report_content import ReportContent


def render_pdf(content: ReportContent) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("MaintenAITitle", parent=styles["Title"], textColor=colors.HexColor("#0B0E11"))
    meta_style = ParagraphStyle("MaintenAIMeta", parent=styles["Normal"], textColor=colors.HexColor("#6B7280"))

    story = [
        Paragraph(content.title, title_style),
        Paragraph(
            f"Generated {content.generated_at:%Y-%m-%d %H:%M UTC} \u00b7 "
            f"Period {content.start_date:%Y-%m-%d} to {content.end_date:%Y-%m-%d}",
            meta_style,
        ),
        Spacer(1, 18),
    ]

    if content.narrative:
        story.append(Paragraph("Analysis", styles["Heading2"]))
        for paragraph in content.narrative.split("\n\n"):
            if paragraph.strip():
                story.append(Paragraph(paragraph.strip(), styles["BodyText"]))
                story.append(Spacer(1, 6))
        story.append(Spacer(1, 12))

    if content.equipment_rows:
        story.append(Paragraph("Equipment Summary", styles["Heading2"]))
        story.append(
            _build_table(
                ["Name", "Tag", "Category", "Status", "Health"],
                [
                    [
                        r["name"],
                        r["tag"],
                        r["category"],
                        r["status"],
                        f"{r['health_score']:.0f}%" if r["health_score"] is not None else "\u2014",
                    ]
                    for r in content.equipment_rows
                ],
            )
        )
        story.append(Spacer(1, 16))

    if content.alarm_rows:
        story.append(Paragraph("Alarms", styles["Heading2"]))
        story.append(
            _build_table(
                ["Equipment", "Message", "Severity", "Status", "Time"],
                [
                    [r["equipment"], r["message"], r["severity"].upper(), r["status"], f"{r['created_at']:%Y-%m-%d %H:%M}"]
                    for r in content.alarm_rows
                ],
            )
        )
    else:
        story.append(Paragraph("No alarms recorded in this period.", styles["BodyText"]))

    doc.build(story)
    return buffer.getvalue()


def _build_table(headers: list[str], rows: list[list[str]]) -> Table:
    data = [headers] + rows
    table = Table(data, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12161C")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E5EA")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F8FA")]),
            ]
        )
    )
    return table


def render_xlsx(content: ReportContent) -> bytes:
    wb = Workbook()

    summary_ws = wb.active
    summary_ws.title = "Summary"
    summary_ws["A1"] = content.title
    summary_ws["A1"].font = Font(bold=True, size=14)
    summary_ws["A2"] = f"Generated {content.generated_at:%Y-%m-%d %H:%M UTC}"
    summary_ws["A3"] = f"Period: {content.start_date:%Y-%m-%d} to {content.end_date:%Y-%m-%d}"
    if content.narrative:
        summary_ws["A5"] = "Analysis"
        summary_ws["A5"].font = Font(bold=True)
        summary_ws["A6"] = content.narrative
        summary_ws["A6"].alignment = summary_ws["A6"].alignment.copy(wrap_text=True)
        summary_ws.row_dimensions[6].height = 120

    equipment_ws = wb.create_sheet("Equipment")
    equipment_ws.append(["Name", "Tag", "Category", "Status", "Health Score"])
    for cell in equipment_ws[1]:
        cell.font = Font(bold=True)
    for r in content.equipment_rows:
        equipment_ws.append([r["name"], r["tag"], r["category"], r["status"], r["health_score"]])

    alarms_ws = wb.create_sheet("Alarms")
    alarms_ws.append(["Equipment", "Message", "Severity", "Status", "Timestamp"])
    for cell in alarms_ws[1]:
        cell.font = Font(bold=True)
    for r in content.alarm_rows:
        alarms_ws.append(
            [r["equipment"], r["message"], r["severity"], r["status"], r["created_at"].strftime("%Y-%m-%d %H:%M")]
        )

    for ws in (equipment_ws, alarms_ws):
        for column_cells in ws.columns:
            length = max((len(str(c.value)) if c.value is not None else 0) for c in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = min(max(length + 2, 10), 50)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
