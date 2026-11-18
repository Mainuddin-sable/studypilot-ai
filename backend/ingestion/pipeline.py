
"""
StudyPilot - PDF Ingestion Pipeline

Purpose:
Connect PDF extraction, text chunking,
embedding generation, and ChromaDB storage.
"""

from pathlib import Path

from backend.ingestion.pdf_loader import extract_text_from_pdf
from backend.ingestion.text_chunker import chunk_pages
from backend.embeddings.embedder import generate_embeddings
from backend.database.vector_store import store_chunks


def ingest_pdf(
    pdf_path: str,
    user_id: str
) -> dict:
    """
    Process a PDF and store its chunks in ChromaDB.

    Returns:
        Summary of the ingestion process.
    """

    path = Path(pdf_path)

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    # 1. Extract text from PDF
    pages = extract_text_from_pdf(str(path))

    if not pages:
        raise ValueError("No extractable text found in PDF.")

    # 2. Split extracted text into chunks
    chunks = chunk_pages(
        pages=pages,
        filename=path.name
    )

    if not chunks:
        raise ValueError("No text chunks were generated.")

    # 3. Generate embeddings
    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    # 4. Store chunks and embeddings
    stored_count = store_chunks(
        user_id=user_id,
        chunks=chunks,
        embeddings=embeddings
    )

    return {
        "filename": path.name,
        "pages_extracted": len(pages),
        "chunks_created": len(chunks),
        "chunks_stored": stored_count,
        "user_id": user_id
    }
