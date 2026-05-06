import requests

from app.config import EMBEDDING_MODEL_NAME, OLLAMA_BASE_URL


class EmbeddingError(RuntimeError):
    pass


def initialize_embedding_model() -> None:
    """Fail fast if Ollama or the embedding model is unavailable."""
    embed_text("startup check")


def embed_text(text: str) -> list[float]:
    """Generate an embedding with Ollama and return it as a Python list."""
    if not text.strip():
        raise EmbeddingError("Cannot embed empty text.")

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": EMBEDDING_MODEL_NAME, "input": text},
            timeout=60,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise EmbeddingError(
            f"Failed to generate embedding with Ollama model '{EMBEDDING_MODEL_NAME}'. "
            f"Confirm Ollama is running at {OLLAMA_BASE_URL} and the model is pulled."
        ) from exc

    data = response.json()
    embeddings = data.get("embeddings")

    if not embeddings or not isinstance(embeddings, list) or not embeddings[0]:
        raise EmbeddingError("Ollama embedding response did not include embeddings.")

    return list(embeddings[0])
