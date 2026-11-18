
"""
StudyPilot - PDF Loader Tests

Tests:
1. PDF text extraction.
2. Page number preservation.
3. Invalid file handling.
"""

import pymupdf
import pytest

from backend.ingestion.pdf_loader import extract_text_from_pdf


def create_sample_pdf(pdf_path):
    """Create a temporary PDF for testing."""

    document = pymupdf.open()

    page1 = document.new_page()
    page1.insert_text((50, 50), "Introduction to Machine Learning")

    page2 = document.new_page()
    page2.insert_text((50, 50), "Supervised Learning")

    document.save(pdf_path)
    document.close()


def test_pdf_text_extraction(tmp_path):
    """Check whether PDF text is extracted correctly."""

    pdf_path = tmp_path / "sample.pdf"
    create_sample_pdf(pdf_path)

    pages = extract_text_from_pdf(str(pdf_path))

    assert len(pages) == 2
    assert "Introduction to Machine Learning" in pages[0]["text"]
    assert "Supervised Learning" in pages[1]["text"]


def test_page_numbers(tmp_path):
    """Check whether original page numbers are preserved."""

    pdf_path = tmp_path / "sample.pdf"
    create_sample_pdf(pdf_path)

    pages = extract_text_from_pdf(str(pdf_path))

    assert pages[0]["page_number"] == 1
    assert pages[1]["page_number"] == 2


def test_missing_pdf():
    """Check handling of missing PDF files."""

    with pytest.raises(FileNotFoundError):
        extract_text_from_pdf("missing.pdf")


def test_rejects_non_pdf_file(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("This is not a PDF.")

    with pytest.raises(ValueError, match="Only PDF files are supported"):
        extract_text_from_pdf(str(file_path))


def test_skips_blank_pages_and_preserves_page_numbers(tmp_path):
    pdf_path = tmp_path / "blank_pages.pdf"

    with pymupdf.open() as document:
        page1 = document.new_page()
        page1.insert_text((50, 50), "First page")

        document.new_page()  # Blank second page

        page3 = document.new_page()
        page3.insert_text((50, 50), "Third page")

        document.save(pdf_path)

    pages = extract_text_from_pdf(str(pdf_path))

    assert len(pages) == 2
    assert pages[0]["page_number"] == 1
    assert pages[1]["page_number"] == 3