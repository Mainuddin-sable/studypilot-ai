
"""
StudyPilot - Vector Store

Purpose:
Store and retrieve document chunks using ChromaDB.
Every operation is scoped to a user ID.
"""

from pathlib import Path

import chromadb

from backend.config import DATA_DIR


# Persistent database location
CHROMA_DIR = DATA_DIR / "chroma_db"

# Create the directory if it does not exist
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


# Initialize ChromaDB
_client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)


def get_collection():
    """
    Get or create the StudyPilot document collection.
    """

    return _client.get_or_create_collection(
        name="studypilot_documents",
        metadata={"hnsw:space": "cosine"}
    )


def store_chunks(
    user_id: str,
    chunks: list[dict],
    embeddings: list[list[float]]
) -> int:
    """
    Store document chunks and their embeddings.

    Each chunk must contain:
    - text
    - filename
    - page_number
    """

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not chunks:
        raise ValueError("No chunks provided.")

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count must match.")

    collection = get_collection()

    ids = []
    documents = []
    metadatas = []

    for index, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):

        if not chunk.get("text", "").strip():
            raise ValueError("Chunk text cannot be empty.")

        ids.append(f"{user_id}_{index}_{chunk['filename']}_{chunk['page_number']}")

        documents.append(chunk["text"])

        metadatas.append({
            "user_id": user_id,
            "filename": chunk["filename"],
            "page_number": int(chunk["page_number"])
        })

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)



def search_chunks(
    user_id: str,
    query_embedding: list[float],
    n_results: int = 3
) -> list[dict]:
    """
    Search for candidate chunks within one user's documents.

    Keep same-page candidates here so the retriever can rank their text
    before selecting a diverse set of source pages.
    """

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not query_embedding:
        raise ValueError("Query embedding cannot be empty.")

    if n_results <= 0:
        raise ValueError("n_results must be positive.")

    collection = get_collection()

    # Retrieve extra candidates for selection
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results * 3, collection.count()),
        where={"user_id": user_id}
    )

    retrieved_chunks = []

    for index in range(len(results["ids"][0])):
        metadata = results["metadatas"][0][index]

        retrieved_chunks.append({
            "text": results["documents"][0][index],
            "filename": metadata["filename"],
            "page_number": metadata["page_number"],
            "distance": results["distances"][0][index]
        })

    return retrieved_chunks



def delete_user_documents(user_id: str) -> int:
    """
    Delete all stored chunks belonging to one user.
    """

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    collection = get_collection()

    existing = collection.get(
        where={"user_id": user_id}
    )

    if not existing["ids"]:
        return 0

    deleted_count = len(existing["ids"])

    collection.delete(
        where={"user_id": user_id}
    )

    return deleted_count
