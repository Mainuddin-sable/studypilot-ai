
from backend.database.vector_store import (
    store_chunks,
    search_chunks,
    delete_user_documents
)


# Create 384-dimensional test vectors
embedding_1 = [1.0] + [0.0] * 383
embedding_2 = [0.0, 1.0] + [0.0] * 382


def test_store_and_search_chunks():

    user_id = "test_student_001"

    chunks = [
        {
            "text": "Machine learning is a branch of artificial intelligence.",
            "filename": "machine_learning.pdf",
            "page_number": 1
        },
        {
            "text": "Neural networks are used in deep learning.",
            "filename": "deep_learning.pdf",
            "page_number": 2
        }
    ]

    embeddings = [embedding_1, embedding_2]

    stored_count = store_chunks(user_id, chunks, embeddings)

    assert stored_count == 2

    results = search_chunks(
        user_id,
        embedding_1,
        n_results=2
    )

    assert len(results) == 2
    assert results[0]["filename"] == "machine_learning.pdf"


def test_delete_user_documents():

    user_id = "test_student_002"

    chunks = [
        {
            "text": "Python is a programming language.",
            "filename": "python.pdf",
            "page_number": 1
        }
    ]

    store_chunks(user_id, chunks, [embedding_1])

    deleted_count = delete_user_documents(user_id)

    assert deleted_count == 1

    results = search_chunks(
        user_id,
        embedding_1
    )

    assert results == []


import uuid


def test_user_data_isolation():

    # Generate unique IDs for two students
    student_a = f"student_a_{uuid.uuid4().hex}"
    student_b = f"student_b_{uuid.uuid4().hex}"

    # Create separate documents for each student
    chunks_a = [
        {
            "text": "Student A is studying machine learning.",
            "filename": "student_a_notes.pdf",
            "page_number": 1
        }
    ]

    chunks_b = [
        {
            "text": "Student B is studying cybersecurity.",
            "filename": "student_b_notes.pdf",
            "page_number": 1
        }
    ]

    # Use 384-dimensional vectors
    vector_a = [1.0] + [0.0] * 383
    vector_b = [0.0, 1.0] + [0.0] * 382

    try:
        # Store each student's documents separately
        store_chunks(student_a, chunks_a, [vector_a])
        store_chunks(student_b, chunks_b, [vector_b])

        # Student A searches their own documents
        results_a = search_chunks(
            student_a,
            vector_a,
            n_results=5
        )

        # Student B searches their own documents
        results_b = search_chunks(
            student_b,
            vector_b,
            n_results=5
        )

        # Verify each student sees only their own content
        assert len(results_a) == 1
        assert results_a[0]["filename"] == "student_a_notes.pdf"

        assert len(results_b) == 1
        assert results_b[0]["filename"] == "student_b_notes.pdf"

        # Delete Student A's documents
        deleted_count = delete_user_documents(student_a)

        assert deleted_count == 1

        # Student B's documents must still exist
        results_b_after = search_chunks(
            student_b,
            vector_b,
            n_results=5
        )

        assert len(results_b_after) == 1
        assert results_b_after[0]["filename"] == "student_b_notes.pdf"

    finally:
        # Clean up both test users
        delete_user_documents(student_a)
        delete_user_documents(student_b)
