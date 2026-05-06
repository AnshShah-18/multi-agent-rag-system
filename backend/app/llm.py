import logging

import requests

from app.config import GENERATION_MODEL_NAME, OLLAMA_BASE_URL


FALLBACK_ANSWER = "I could not find the answer in the retrieved documents."


class LLMError(RuntimeError):
    pass


logger = logging.getLogger("uvicorn.error")


def build_rag_prompt(question: str, retrieved_chunks: list[dict]) -> str:
    context_blocks = []
    for index, chunk in enumerate(retrieved_chunks, start=1):
        context_blocks.append(
            "\n".join(
                [
                    f"[Source {index}]",
                    f"Filename: {chunk.get('filename')}",
                    f"Chunk ID: {chunk.get('chunk_id')}",
                    f"Text: {chunk.get('chunk_text', '')}",
                ]
            )
        )

    context = "\n\n".join(context_blocks) if context_blocks else "No context retrieved."

    return f"""You are a grounded retrieval-augmented generation assistant.

Answer the question ONLY using the retrieved context below.
Do not use outside knowledge.
Do not invent facts, filenames, citations, or details.
If the answer is not in the retrieved context, say exactly:
"{FALLBACK_ANSWER}"

Retrieved context:
{context}

Question:
{question}

Answer:"""


def generate_answer(question: str, retrieved_chunks: list[dict]) -> str:
    prompt = build_rag_prompt(question=question, retrieved_chunks=retrieved_chunks)
    logger.info(
        "Generated RAG prompt with %s retrieved chunks and %s characters.",
        len(retrieved_chunks),
        len(prompt),
    )

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": GENERATION_MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=120,
        )
        response.raise_for_status()
    except requests.Timeout as exc:
        logger.exception("Ollama generation timed out.")
        raise LLMError(
            f"Ollama generation timed out while using model '{GENERATION_MODEL_NAME}'."
        ) from exc
    except requests.RequestException as exc:
        logger.exception("Ollama generation request failed.")
        raise LLMError(
            f"Failed to generate answer with Ollama model '{GENERATION_MODEL_NAME}'. "
            f"Confirm Ollama is running at {OLLAMA_BASE_URL} and the model is pulled."
        ) from exc

    try:
        data = response.json()
    except ValueError as exc:
        logger.exception("Ollama generation returned invalid JSON.")
        raise LLMError("Ollama generation response was not valid JSON.") from exc

    answer = data.get("response")
    if not isinstance(answer, str) or not answer.strip():
        logger.error("Ollama generation response did not include answer text.")
        raise LLMError("Ollama generation response did not include answer text.")

    logger.info("Ollama generation succeeded.")
    return answer.strip()
