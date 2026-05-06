from uuid import uuid4

from qdrant_client.http.models import PointStruct

from app.chunking import chunk_text
from app.config import CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME
from app.embeddings import embed_text
from app.qdrant_client import ensure_collection, get_qdrant_client


def ingest_text_document(filename: str, text: str) -> dict:
    client = get_qdrant_client()
    ensure_collection(client)

    document_id = str(uuid4())
    chunks = chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)

    points = [
        PointStruct(
            id=str(uuid4()),
            vector=embed_text(chunk.text),
            payload={
                "document_id": document_id,
                "filename": filename,
                "chunk_id": chunk.chunk_id,
                "chunk_text": chunk.text,
            },
        )
        for chunk in chunks
    ]

    if points:
        client.upsert(collection_name=COLLECTION_NAME, points=points)

    return {
        "document_id": document_id,
        "filename": filename,
        "chunks_stored": len(points),
    }
