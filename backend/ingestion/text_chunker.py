
"""
StudyPilot - Text Chunker

Purpose:
Split extracted PDF text into smaller overlapping chunks.
Preserve page number and document metadata.
"""


def chunk_pages(
    pages: list[dict],
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 200
) -> list[dict]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    chunks = []
    step = chunk_size - overlap

    for page in pages:

        text = page["text"].strip()
        page_number = page["page_number"]

        for start in range(0, len(text), step):
            chunk_text = text[start:start + chunk_size]

            if not chunk_text:
                continue

            chunks.append({
                "text": chunk_text,
                "filename": filename,
                "page_number": page_number
            })

    return chunks
