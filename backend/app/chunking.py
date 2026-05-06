from dataclasses import dataclass


@dataclass
class TextChunk:
    chunk_id: int
    text: str


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[TextChunk]:
    """Split text into overlapping character chunks.

    Character chunks are simple and predictable for Phase 1. A later phase can
    swap this for token-aware or structure-aware chunking without changing the
    upload endpoint shape.
    """
    clean_text = " ".join(text.split())
    if not clean_text:
        return []

    chunks: list[TextChunk] = []
    start = 0
    chunk_id = 0

    while start < len(clean_text):
        end = start + chunk_size
        chunks.append(TextChunk(chunk_id=chunk_id, text=clean_text[start:end]))
        chunk_id += 1

        if end >= len(clean_text):
            break
        start = max(end - overlap, start + 1)

    return chunks
