from app.models.document import DocumentType
from app.services.document_service import chunk_text, extract_text


def test_extract_csv():
    csv_bytes = b"tag,description\nPMP-101,Jack pump\nVFD-201,Feed water VFD"
    text = extract_text(csv_bytes, DocumentType.CSV)
    assert "PMP-101" in text
    assert "Jack pump" in text


def test_chunk_text_respects_paragraph_boundaries():
    paragraphs = [f"Paragraph {i} " + "x" * 50 for i in range(20)]
    text = "\n".join(paragraphs)
    chunks = chunk_text(text, chunk_size=300, overlap=30)

    assert len(chunks) > 1
    assert all(len(c) <= 300 + 30 + 1 for c in chunks)  # allow for overlap prefix + joining newline
    # every original paragraph should show up somewhere in the chunk set
    joined = "\n".join(chunks)
    for p in paragraphs:
        assert p in joined


def test_chunk_text_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   \n  ") == []


def test_chunk_text_handles_oversized_single_paragraph():
    huge_line = "y" * 5000
    chunks = chunk_text(huge_line, chunk_size=1000, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) <= 1101 for c in chunks)
