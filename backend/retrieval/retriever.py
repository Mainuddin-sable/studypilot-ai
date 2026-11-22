
"""
StudyPilot - Retriever Module

Purpose:
Retrieve useful document passages for a student's question.
"""

import re

from backend.embeddings.embedder import generate_embeddings
from backend.database.vector_store import search_chunks


QUERY_STOP_WORDS = {
    "a", "about", "an", "and", "are", "as", "at", "cite", "could",
    "do", "does", "for", "from", "how", "i", "in", "is", "it", "me",
    "of", "on", "or", "page", "pdf", "please", "show", "stated", "tell",
    "that", "the", "this", "to", "use", "what", "when", "where", "which",
    "who", "why", "with", "would", "you",
}


def _lexical_overlap(query: str, text: str) -> float:
    query_terms = {
        term for term in re.findall(r"[a-z0-9]+", query.casefold())
        if len(term) > 1 and term not in QUERY_STOP_WORDS
    }
    if not query_terms:
        return 0.0
    text_terms = set(re.findall(r"[a-z0-9]+", text.casefold()))
    return len(query_terms & text_terms) / len(query_terms)


def retrieve_relevant_chunks(
    user_id: str,
    query: str,
    n_results: int = 3
) -> list[dict]:

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if n_results <= 0:
        raise ValueError("n_results must be positive.")

    # Step 1: Embed the question
    query_embeddings = generate_embeddings([query])

    # Step 2: Retrieve a broad candidate pool. Several chunks may come from
    # the same page, so keep them until their text has been ranked.
    candidates = search_chunks(
        user_id=user_id,
        query_embedding=query_embeddings[0],
        n_results=max(n_results * 5, 10)
    )

    candidates.sort(
        key=lambda chunk: float(chunk.get("distance", 1.0))
        - (0.18 * _lexical_overlap(query, chunk.get("text", "")))
    )

    # Step 3: Filter unusable passages
    useful_chunks = []
    seen_pages = set()

    for chunk in candidates:
        text = chunk.get("text", "").strip()

        if not text:
            continue

        words = text.split()

        # Skip extremely short fragments
        if len(words) < 8:
            continue

        # Skip heading-only fragments
        if len(text) < 80 and not any(
            punctuation in text
            for punctuation in [".", "?", "!"]
        ):
            continue

        page_key = (chunk.get("filename", ""), chunk.get("page_number"))
        if page_key in seen_pages:
            continue
        seen_pages.add(page_key)

        useful_chunks.append(chunk)

        if len(useful_chunks) >= n_results:
            break

    return useful_chunks
