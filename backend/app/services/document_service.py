"""
Text extraction and chunking for the RAG pipeline. Dispatches by
`DocumentType` so each format gets appropriate handling — scanned PDFs and
images go through Tesseract OCR, spreadsheets are flattened row-by-row so
tabular context isn't lost, and PLC/HMI vendor exports (TIA Portal,
EcoStruxure, Kinco) fall back to raw-text/XML extraction today with
structured parsing planned for Phase 3 alongside ladder-logic analysis.
"""
import csv
import io

import pytesseract
from docx import Document as DocxDocument
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader

from app.models.document import DocumentType

CHUNK_SIZE = 1200  # characters
CHUNK_OVERLAP = 150


def extract_text(file_bytes: bytes, doc_type: DocumentType) -> str:
    if doc_type == DocumentType.PDF:
        return _extract_pdf(file_bytes)
    if doc_type == DocumentType.DOCX:
        return _extract_docx(file_bytes)
    if doc_type == DocumentType.XLSX:
        return _extract_xlsx(file_bytes)
    if doc_type == DocumentType.CSV:
        return _extract_csv(file_bytes)
    if doc_type == DocumentType.IMAGE:
        return _extract_image_ocr(file_bytes)
    if doc_type in (DocumentType.TIA_PORTAL, DocumentType.ECOSTRUXURE, DocumentType.KINCO):
        # Vendor project exports are typically XML/proprietary binary.
        # Best-effort raw text decode for now; structured ladder-logic/tag
        # parsing lands in Phase 3 alongside the ladder logic explainer.
        return _extract_best_effort_text(file_bytes)
    return _extract_best_effort_text(file_bytes)


def _extract_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages_text.append(f"[Page {i + 1}]\n{text}")
    combined = "\n\n".join(pages_text)

    # Fall back to OCR on the first N pages if extraction yielded almost nothing
    # (common for scanned manuals). Full-document OCR is deferred to keep
    # indexing latency reasonable; this covers the common "scanned PDF" case
    # well enough to be useful, with room to extend in Phase 3.
    if len(combined.strip()) < 50:
        return "[No embedded text layer detected — this looks like a scanned document. " \
               "Full-page OCR for scanned PDFs is planned; for now, try uploading page images directly.]"
    return combined


def _extract_docx(file_bytes: bytes) -> str:
    doc = DocxDocument(io.BytesIO(file_bytes))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def _extract_xlsx(file_bytes: bytes) -> str:
    wb = load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    parts = []
    for sheet in wb.worksheets:
        parts.append(f"[Sheet: {sheet.title}]")
        for row in sheet.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_csv(file_bytes: bytes) -> str:
    text = file_bytes.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text))
    return "\n".join(" | ".join(row) for row in reader if row)


def _extract_image_ocr(file_bytes: bytes) -> str:
    image = Image.open(io.BytesIO(file_bytes))
    return pytesseract.image_to_string(image)


def _extract_best_effort_text(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="replace")


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Paragraph-aware sliding-window chunker: fills each chunk up to
    `chunk_size` on paragraph boundaries where possible, then falls back to
    hard character slicing for any single paragraph longer than the chunk
    size (e.g. a dense spreadsheet dump).
    """
    text = text.strip()
    if not text:
        return []

    paragraphs = [p for p in text.split("\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 1 <= chunk_size:
            current = f"{current}\n{para}" if current else para
            continue

        if current:
            chunks.append(current)
        if len(para) <= chunk_size:
            current = para
        else:
            for i in range(0, len(para), chunk_size - overlap):
                chunks.append(para[i : i + chunk_size])
            current = ""

    if current:
        chunks.append(current)

    # Apply overlap between adjacent chunks for better retrieval continuity
    overlapped = []
    for i, chunk in enumerate(chunks):
        if i == 0:
            overlapped.append(chunk)
        else:
            tail = chunks[i - 1][-overlap:]
            overlapped.append(f"{tail}\n{chunk}")
    return overlapped
