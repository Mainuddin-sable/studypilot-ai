
"""
StudyPilot - Context Builder

Purpose:
Convert retrieved document chunks into structured,
source-labelled context for an LLM.
"""


def build_context(
    retrieved_chunks: list[dict],
    max_context_chars: int = 6000
) -> str:
    """
    Build structured context from retrieved PDF chunks.

    Each chunk must contain:
    - text
    - filename
    - page_number

    Returns:
        Formatted context string with source information.
    """

    if max_context_chars <= 0:
        raise ValueError("max_context_chars must be positive.")

    if not retrieved_chunks:
        return ""

    context_parts = []
    current_length = 0

    for index, chunk in enumerate(retrieved_chunks, start=1):

        text = chunk.get("text", "").strip()
        filename = chunk.get("filename", "Unknown document")
        page_number = chunk.get("page_number", "Unknown")

        if not text:
            continue

        source_header = (
            f"SOURCE {index}\n"
            f"Document: {filename}\n"
            f"Page: {page_number}\n"
            "Content:\n"
        )

        separator = "\n\n"
        remaining = max_context_chars - current_length

        if remaining <= 0:
            break

        available_text_length = (
            remaining - len(separator) - len(source_header)
        )

        if available_text_length <= 0:
            break

        content = text[:available_text_length]

        source_block = source_header + content

        if context_parts:
            source_block = separator + source_block

        context_parts.append(source_block)
        current_length += len(source_block)

        if len(content) < len(text):
            break

    return "".join(context_parts)
