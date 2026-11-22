
import uuid
import pymupdf

from backend.ingestion.pipeline import ingest_pdf
from backend.database.vector_store import delete_user_documents

import pytest

from backend.retrieval import retriever


def test_rejects_empty_query():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        retriever.retrieve_relevant_chunks(
            user_id="student_001",
            query=""
        )


def test_rejects_whitespace_query():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        retriever.retrieve_relevant_chunks(
            user_id="student_001",
            query="   "
        )


def test_retrieves_relevant_chunks(monkeypatch):
    fake_embedding = [[0.1, 0.2, 0.3]]

    expected_chunks = [
        {
            "text": "Machine learning uses algorithms to learn from data.",
            "filename": "machine_learning.pdf",
            "page_number": 2
        }
    ]

    def fake_generate_embeddings(texts):
        assert texts == ["What is machine learning?"]
        return fake_embedding

    def fake_search_chunks(user_id, query_embedding, n_results):
        assert user_id == "student_001"
        assert query_embedding == fake_embedding[0]
        assert n_results == 15
        return expected_chunks

    monkeypatch.setattr(
        retriever,
        "generate_embeddings",
        fake_generate_embeddings
    )

    monkeypatch.setattr(
        retriever,
        "search_chunks",
        fake_search_chunks
    )

    result = retriever.retrieve_relevant_chunks(
        user_id="student_001",
        query="What is machine learning?"
    )

    assert result == expected_chunks


def test_reranks_precise_aim_chunk_before_same_page_duplicate(monkeypatch):
    candidates = [
        {
            "text": "The experiment demonstrates controlled image generation through a Conditional GAN architecture.",
            "filename": "Exp 3.pdf",
            "page_number": 1,
            "distance": 0.86,
        },
        {
            "text": "A Conditional GAN extends a GAN by providing additional information to its Generator and Discriminator.",
            "filename": "Exp 3.pdf",
            "page_number": 2,
            "distance": 0.84,
        },
        {
            "text": "Experiment: Conditional Generative Adversarial Networks. 1. Aim: To design and implement a Conditional GAN using TensorFlow and Keras for controlled image generation.",
            "filename": "Exp 3.pdf",
            "page_number": 1,
            "distance": 0.94,
        },
    ]
    monkeypatch.setattr(retriever, "generate_embeddings", lambda texts: [[0.1, 0.2]])
    monkeypatch.setattr(retriever, "search_chunks", lambda **kwargs: candidates)

    results = retriever.retrieve_relevant_chunks(
        user_id="student_001",
        query="What is the stated aim of this experiment?",
        n_results=2,
    )

    assert results[0]["page_number"] == 1
    assert "1. Aim" in results[0]["text"]
    assert len({(item["filename"], item["page_number"]) for item in results}) == len(results)


def test_real_pdf_retrieval_end_to_end(tmp_path):

    user_id = f"retriever_test_{uuid.uuid4().hex}"
    pdf_path = tmp_path / "machine_learning.pdf"

    # Create a real PDF with known information
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (72, 72),
            "Machine learning is a branch of artificial intelligence. "
            "It enables computers to learn patterns from data "
            "and make predictions without explicit programming."
        )
        document.save(pdf_path)

    try:
        # Ingest the PDF using the actual pipeline
        ingestion_result = ingest_pdf(
            pdf_path=str(pdf_path),
            user_id=user_id
        )

        assert ingestion_result["chunks_stored"] > 0

        # Retrieve using the actual embedding model and ChromaDB
        results = retriever.retrieve_relevant_chunks(
            user_id=user_id,
            query="What is machine learning?",
            n_results=3
        )

        # Verify the retrieved document
        assert len(results) > 0
        assert results[0]["filename"] == "machine_learning.pdf"
        assert results[0]["page_number"] == 1
        assert "machine learning" in results[0]["text"].lower()

    finally:
        # Remove test data from ChromaDB
        delete_user_documents(user_id)


def test_retrieves_relevant_chunks_from_multiple_pdfs(tmp_path):

    user_id = f"multi_pdf_test_{uuid.uuid4().hex}"

    machine_pdf = tmp_path / "machine_learning.pdf"
    deep_pdf = tmp_path / "deep_learning.pdf"

    # Create the first PDF
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (72, 72),
            "Machine learning enables computers to learn patterns "
            "from training data and make predictions."
        )
        document.save(machine_pdf)

    # Create the second PDF
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (72, 72),
            "Deep learning uses artificial neural networks "
            "with multiple layers to learn complex patterns."
        )
        document.save(deep_pdf)

    try:
        # Ingest both PDFs for the same student
        ingest_pdf(str(machine_pdf), user_id)
        ingest_pdf(str(deep_pdf), user_id)

        # Ask a question about machine learning
        machine_results = retriever.retrieve_relevant_chunks(
            user_id=user_id,
            query="How do computers learn patterns from training data?",
            n_results=3
        )

        # Ask a question about deep learning
        deep_results = retriever.retrieve_relevant_chunks(
            user_id=user_id,
            query="What are neural networks with multiple layers?",
            n_results=3
        )

        # Verify the correct source is retrieved
        assert any(
            result["filename"] == "machine_learning.pdf"
            for result in machine_results
        )

        assert any(
            result["filename"] == "deep_learning.pdf"
            for result in deep_results
        )

    finally:
        delete_user_documents(user_id)
