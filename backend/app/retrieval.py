from app.config import COLLECTION_NAME
from app.qdrant_client import ensure_collection, get_qdrant_client


def retrieve_relevant_chunks(query_vector: list[float], limit: int = 5) -> dict:
    client = get_qdrant_client()
    ensure_collection(client)

    results = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=query_vector,
        limit=limit,
        with_payload=True,
    )

    retrieved_chunks = []
    citations = []

    for result in results:
        payload = result.payload or {}
        citation = {
            "document_id": payload.get("document_id"),
            "filename": payload.get("filename"),
            "chunk_id": payload.get("chunk_id"),
            "score": result.score,
        }
        citations.append(citation)
        retrieved_chunks.append(
            {
                **citation,
                "chunk_text": payload.get("chunk_text", ""),
            }
        )

    return {
        "retrieved_chunks": retrieved_chunks,
        "citations": citations,
    }
