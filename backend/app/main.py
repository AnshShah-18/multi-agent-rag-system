from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.embeddings import EmbeddingError, embed_text, initialize_embedding_model
from app.ingest import ingest_text_document
from app.llm import LLMError, generate_answer
from app.qdrant_client import get_qdrant_client
from app.retrieval import retrieve_relevant_chunks


logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        initialize_embedding_model()
    except EmbeddingError:
        raise
    except Exception as exc:
        raise EmbeddingError("Embedding startup initialization failed.") from exc

    yield


app = FastAPI(title="Local RAG API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    qdrant_status = "ok"
    try:
        get_qdrant_client().get_collections()
    except Exception as exc:
        qdrant_status = f"error: {exc}"

    return {"api": "ok", "qdrant": qdrant_status}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are supported in Phase 1.")

    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="File must be valid UTF-8 text.") from exc

    if not text.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    return ingest_text_document(filename=file.filename, text=text)


@app.post("/query")
def query_documents(request: QueryRequest) -> dict:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        logger.info("Embedding user query.")
        query_vector = embed_text(question)
        retrieval_result = retrieve_relevant_chunks(query_vector=query_vector, limit=5)
        logger.info(
            "Retrieved %s chunks for query.",
            len(retrieval_result["retrieved_chunks"]),
        )
        answer = generate_answer(
            question=question,
            retrieved_chunks=retrieval_result["retrieved_chunks"],
        )
    except EmbeddingError as exc:
        logger.exception("Query embedding failed.")
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LLMError as exc:
        logger.exception("Ollama answer generation failed.")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "answer": answer,
        **retrieval_result,
    }
