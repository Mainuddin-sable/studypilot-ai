
import uuid
import pytest
import pymupdf

from backend.ingestion.pipeline import ingest_pdf
from backend.embeddings.embedder import generate_embeddings
from backend.database.vector_store import (
    search_chunks,
    delete_user_documents
)


def test_complete_pdf_ingestion_pipeline(tmp_path):

    # Create a unique test user
    user_id = f"pipeline_test_{uuid.uuid4().hex}"

    # Create a temporary real PDF
    pdf_path = tmp_path / "machine_learning.pdf"

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (72, 72),
            "Machine learning is a branch of artificial intelligence. "
            "It allows computers to learn patterns from data."
        )
        document.save(pdf_path)

    try:
        # Run the complete ingestion pipeline
        result = ingest_pdf(
            pdf_path=str(pdf_path),
            user_id=user_id
        )

        assert result["filename"] == "machine_learning.pdf"
        assert result["pages_extracted"] == 1
        assert result["chunks_created"] > 0
        assert result["chunks_stored"] == result["chunks_created"]

        # Generate an embedding for a search question
        query_embedding = generate_embeddings([
            "What is machine learning?"
        ])[0]

        # Search the stored PDF content
        results = search_chunks(
            user_id=user_id,
            query_embedding=query_embedding,
            n_results=3
        )

        assert len(results) > 0

        assert results[0]["page_number"] == 1

        assert "machine learning" in results[0]["text"].lower()

    finally:
        # Clean up test data
        delete_user_documents(user_id)

def test_ingest_pdf_rejects_empty_user_id(tmp_path):
    pdf_path = tmp_path / "test.pdf"

    with pytest.raises(ValueError, match="user_id cannot be empty"):
        ingest_pdf(str(pdf_path), "")


def test_ingest_pdf_rejects_missing_file():
    with pytest.raises(FileNotFoundError, match="PDF not found"):
        ingest_pdf("missing.pdf", "test_user")


