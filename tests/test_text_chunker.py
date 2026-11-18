
"""
StudyPilot - Text Chunker Tests

Tests:
1. Chunk creation.
2. Chunk size limit.
3. Overlap between chunks.
4. Filename and page metadata.
5. Invalid configuration handling.
"""

import pytest

from backend.ingestion.text_chunker import chunk_pages


def test_chunk_creation():
    pages = [
        {
            "page_number": 1,
            "text": "A" * 2500
        }
    ]

    chunks = chunk_pages(pages, "machine_learning.pdf")

    assert len(chunks) == 4


def test_chunk_size_limit():
    pages = [
        {
            "page_number": 1,
            "text": "A" * 2500
        }
    ]

    chunks = chunk_pages(pages, "machine_learning.pdf")

    assert all(len(chunk["text"]) <= 1000 for chunk in chunks)


def test_chunk_overlap():
    pages = [
        {
            "page_number": 1,
            "text": "A" * 2500
        }
    ]

    chunks = chunk_pages(pages, "machine_learning.pdf")

    assert chunks[0]["text"][-200:] == chunks[1]["text"][:200]


def test_metadata_preservation():
    pages = [
        {
            "page_number": 5,
            "text": "Introduction to Artificial Intelligence"
        }
    ]

    chunks = chunk_pages(pages, "AI_notes.pdf")

    assert chunks[0]["filename"] == "AI_notes.pdf"
    assert chunks[0]["page_number"] == 5


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        chunk_pages([], "test.pdf", chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_pages([], "test.pdf", chunk_size=100, overlap=100)

def test_empty_pages_return_no_chunks():
    chunks = chunk_pages([], "empty.pdf")
    assert chunks == []


def test_blank_page_is_skipped():
    pages = [
        {"page_number": 1, "text": "   "},
        {"page_number": 2, "text": "Machine learning content"}
    ]

    chunks = chunk_pages(pages, "notes.pdf")

    assert len(chunks) == 1
    assert chunks[0]["page_number"] == 2
    assert chunks[0]["text"] == "Machine learning content"