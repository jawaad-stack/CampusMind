"""Unit and UI integration tests for Stage 3 Smart Document Reader (OCR & PDF)."""

import io
import sys
from pathlib import Path

from PIL import Image
import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
from services.document_service import (
    delete_saved_document,
    get_saved_documents,
    parse_academic_text,
    save_document_and_info,
)
from services.ocr_service import extract_document_content


SAMPLE_DIR = PROJECT_ROOT / "assets" / "sample_documents"


def test_real_tesseract_ocr_on_png_and_jpeg():
    """Verify real Tesseract OCR extracts text from PNG and JPEG notice images."""
    png_path = SAMPLE_DIR / "sample_assignment_notice.png"
    png_result = extract_document_content(png_path.name, png_path.read_bytes())

    assert png_result["file_type"] == "PNG"
    assert "Data Structures" in png_result["text"]
    assert "Assignment 2" in png_result["text"]
    assert "20 December 2026" in png_result["text"]

    # Convert PNG to JPEG in memory and test .jpg extension as well
    jpg_buf = io.BytesIO()
    Image.open(png_path).convert("RGB").save(jpg_buf, format="JPEG", quality=95)
    jpg_result = extract_document_content("notice_copy.jpg", jpg_buf.getvalue())
    assert jpg_result["file_type"] == "JPG"
    assert "Data Structures" in jpg_result["text"]


def test_scanned_pdf_uses_ocr_and_extracts_text():
    """Verify an image-only scanned PDF is rendered and read via Tesseract OCR."""
    scanned_pdf = SAMPLE_DIR / "sample_scanned_notice.pdf"
    result = extract_document_content(scanned_pdf.name, scanned_pdf.read_bytes())

    assert result["file_type"] == "PDF"
    assert "Tesseract OCR" in result["method_summary"]
    assert "Software Engineering" in result["text"]
    assert "24 December 2026" in result["text"]


def test_text_pdf_extracts_selectable_text_directly():
    """Verify a normal text PDF extracts text directly without OCR fallback."""
    text_pdf = SAMPLE_DIR / "sample_text_notice.pdf"
    result = extract_document_content(text_pdf.name, text_pdf.read_bytes())

    assert result["file_type"] == "PDF"
    assert "Direct PDF text" in result["method_summary"]
    assert "Computer Networks" in result["text"] or "COMPUTER NETWORKS" in result["text"]
    assert "70%" in result["text"]


def test_unsupported_and_unreadable_documents_fail_gracefully():
    """Verify unsupported formats, corrupt bytes, and blank images raise ValueError."""
    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_document_content("syllabus.docx", b"dummy content")

    with pytest.raises(ValueError, match="Unable to open image"):
        extract_document_content("broken.png", b"not-a-valid-image")

    with pytest.raises(ValueError, match="Unable to open PDF"):
        extract_document_content("broken.pdf", b"not-a-valid-pdf")

    # Blank white image should fail with readable error instead of returning fake text
    blank_buf = io.BytesIO()
    Image.new("RGB", (400, 200), color=(255, 255, 255)).save(blank_buf, format="PNG")
    with pytest.raises(ValueError, match="No readable text"):
        extract_document_content("blank.png", blank_buf.getvalue())


def test_academic_text_parsing_and_sqlite_persistence(tmp_path):
    """Verify regex parsing on the required prompt example and SQLite save/delete."""
    test_db = tmp_path / "stage3_ocr.db"
    initialize_database(db_path=test_db)

    sample_notice = "Data Structures Assignment 2 must be submitted before 20 December 2026."
    parsed = parse_academic_text(sample_notice, db_path=test_db)

    assert parsed["course_name"] == "Data Structures"
    assert parsed["info_type"] == "Assignment"
    assert parsed["title"] == "Assignment 2"
    assert parsed["detected_date"] == "20 December 2026"

    doc_id = save_document_and_info(
        filename="sample_assignment_notice.png",
        file_type="PNG",
        raw_text=sample_notice,
        course_name=parsed["course_name"],
        info_type=parsed["info_type"],
        title=parsed["title"],
        detected_date=parsed["detected_date"],
        summary=parsed["summary"],
        is_confirmed=False,
        db_path=test_db,
    )
    saved = get_saved_documents(db_path=test_db)
    assert len(saved) == 1
    assert saved[0]["document_id"] == doc_id
    assert saved[0]["is_confirmed"] == 0

    delete_saved_document(doc_id, db_path=test_db)
    assert get_saved_documents(db_path=test_db) == []


def test_document_reader_ui_runs_sample_ocr_without_errors():
    """Select Smart Document Reader, pick a sample notice, and verify OCR runs in UI."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    ocr_opt = [opt for opt in radio.options if "Smart Document Reader" in opt][0]
    radio.set_value(ocr_opt).run()
    assert not at.exception

    # Pick sample_assignment_notice.png from the sample selector
    sample_box = at.selectbox[0]
    assert "sample_assignment_notice.png" in sample_box.options
    sample_box.set_value("sample_assignment_notice.png").run()
    assert not at.exception

    # Confirm extracted text appeared in st.code and no error was raised
    assert len(at.error) == 0
    assert any("Data Structures" in c.value for c in at.code)
