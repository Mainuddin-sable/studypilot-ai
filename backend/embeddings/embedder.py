
"""
StudyPilot - Text Embedding Module

Purpose:
Convert text chunks into numerical vectors
using the Sentence Transformers model.
"""

from sentence_transformers import SentenceTransformer


# Model configuration
MODEL_NAME = "all-MiniLM-L6-v2"

# Load the model once when this module is first used
_model = None


def get_embedding_model():
    """
    Load and return the embedding model.
    Reuse the loaded model instead of loading it repeatedly.
    """

    global _model

    if _model is None:
        # The model is already part of StudyPilot's local runtime cache. Load
        # it without remote metadata checks so retrieval works on restricted
        # networks and does not stall while Hugging Face retries.
        _model = SentenceTransformer(MODEL_NAME, local_files_only=True)

    return _model


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Convert a list of text strings into numerical vectors.

    Args:
        texts: List of text chunks.

    Returns:
        List of embedding vectors.
    """

    if not texts:
        raise ValueError("Text list cannot be empty.")

    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise ValueError("Every item must be a non-empty string.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embeddings.tolist()
