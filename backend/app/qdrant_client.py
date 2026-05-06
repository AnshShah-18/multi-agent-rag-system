from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from app.config import COLLECTION_NAME, QDRANT_HOST, QDRANT_PORT, VECTOR_SIZE


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


def ensure_collection(client: QdrantClient) -> None:
    collections = client.get_collections().collections
    collection_names = {collection.name for collection in collections}

    if COLLECTION_NAME not in collection_names:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
