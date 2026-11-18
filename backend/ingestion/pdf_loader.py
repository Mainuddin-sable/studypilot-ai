
"""
StudyPilot - PDF Loader

Purpose:
Extract text from PDF documents while preserving
the original page numbers.
"""

import pymupdf     #open and read pdf document
from pathlib import Path     #path handles file paths


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """
    Extract text from every page of a PDF.

    Args:
        pdf_path: Path to the PDF document.

    Returns:
        A list containing page numbers and extracted text.
    """

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    pages = []

    with pymupdf.open(path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "page_number": page_number,
                    "text": text
                })

    return pages
