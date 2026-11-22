
"""
StudyPilot - Text Chunker

Purpose:
Split extracted PDF text into paragraph-aware,
overlapping chunks while preserving metadata.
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

        if not text:
            continue

        # Split the page into paragraphs
        paragraphs = [
            paragraph.strip()
            for paragraph in text.split("\n")
            if paragraph.strip()
        ]

        # Combine paragraphs into chunks
        current_chunk = ""

        for paragraph in paragraphs:

            # Keep oversized paragraphs by splitting them
            if len(paragraph) > chunk_size:

                if current_chunk:
                    chunks.append({
                        "text": current_chunk,
                        "filename": filename,
                        "page_number": page_number
                    })
                    current_chunk = ""

                for start in range(0, len(paragraph), step):
                    piece = paragraph[start:start + chunk_size]

                    if piece:
                        chunks.append({
                            "text": piece,
                            "filename": filename,
                            "page_number": page_number
                        })

                continue

            candidate = (
                current_chunk + "\n\n" + paragraph
                if current_chunk else paragraph
            )

            if len(candidate) <= chunk_size:
                current_chunk = candidate

            else:
                chunks.append({
                    "text": current_chunk,
                    "filename": filename,
                    "page_number": page_number
                })

                # Retain the ending overlap for the next chunk
                current_chunk = current_chunk[-overlap:] if overlap else ""

                if current_chunk:
                    current_chunk += "\n\n"

                current_chunk += paragraph

        if current_chunk:
            chunks.append({
                "text": current_chunk,
                "filename": filename,
                "page_number": page_number
            })

    return chunks
