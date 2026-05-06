# Multi-Agent RAG System

Phase 1 is a local, production-style RAG starter application. It supports uploading `.txt` technical documents, chunking them, storing Ollama embeddings in Qdrant, retrieving relevant context, and generating grounded answers with citations.

This phase intentionally does not include LangGraph, Neo4j, GCP, Kubernetes, Redis, observability, or cloud deployment.

## Stack

- Backend: Python, FastAPI
- Frontend: Next.js with TypeScript
- Vector database: Qdrant
- Local runtime: Docker Compose
- Embeddings: Ollama `mxbai-embed-large`
- Generation: Ollama `llama3.2`

## How RAG Works

1. A `.txt` file is uploaded to the FastAPI backend.
2. The backend extracts text and splits it into overlapping chunks.
3. Each chunk is embedded locally through Ollama using `mxbai-embed-large`.
4. Chunks, vectors, and metadata are stored in Qdrant.
5. A user question is embedded with the same Ollama embedding model.
6. Qdrant returns the top matching chunks.
7. The backend builds a grounded prompt with retrieved context and the question.
8. Ollama `llama3.2` generates an answer using only the retrieved context.

If the answer is not present in the retrieved context, the prompt instructs the model to respond:

```text
I could not find the answer in the retrieved documents.
```

## Project Structure

```text
multi-agent-rag-system/
  backend/
    app/
      main.py
      config.py
      chunking.py
      embeddings.py
      llm.py
      qdrant_client.py
      ingest.py
      retrieval.py
    requirements.txt
    Dockerfile
  frontend/
    app/
    package.json
    Dockerfile
  docker-compose.yml
  README.md
```

## Ollama Setup

Install and start Ollama on your host machine, then pull the required local models:

```bash
ollama pull mxbai-embed-large
ollama pull llama3.2
```

Confirm Ollama is running:

```bash
curl http://localhost:11434/api/tags
```

The backend container calls Ollama through:

```text
http://host.docker.internal:11434
```

This keeps embeddings and generation local and free while still allowing the Dockerized backend to reach Ollama running on the host.

## Setup

Start the full local stack:

```bash
docker compose up --build
```

Services:

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Qdrant: http://localhost:6333
- Ollama: http://localhost:11434 on the host machine

If you previously ran another embedding model, reset the Qdrant collection data before ingesting new documents because vector dimensions may have changed:

```bash
docker compose down -v
docker compose up --build
```

## API Examples

Health check:

```bash
curl http://localhost:8000/health
```

Upload a text document:

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@./example.txt"
```

Ask a question:

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"What does this document say about deployment?"}'
```

The query response includes the generated answer, retrieved chunks, and citations:

```json
{
  "question": "What does this document say about deployment?",
  "answer": "The document says deployment uses Docker Compose.",
  "retrieved_chunks": [
    {
      "document_id": "uuid",
      "filename": "example.txt",
      "chunk_id": 0,
      "score": 0.42,
      "chunk_text": "..."
    }
  ],
  "citations": [
    {
      "document_id": "uuid",
      "filename": "example.txt",
      "chunk_id": 0,
      "score": 0.42
    }
  ]
}
```

## Troubleshooting

- If the backend fails during startup, confirm Ollama is running on the host and `mxbai-embed-large` is pulled.
- If `/query` returns an Ollama error, confirm `llama3.2` is pulled.
- If uploads fail with a vector dimension error, run `docker compose down -v` and start again so Qdrant recreates the collection for the current embedding model.
- If Docker cannot reach Ollama, confirm the backend has `OLLAMA_BASE_URL=http://host.docker.internal:11434` in `docker-compose.yml`.
- The first request to a model can be slower while Ollama loads it into memory.

## Notes

- Only UTF-8 `.txt` files are supported in Phase 1.
- Embeddings and generated answers run locally through Ollama.
- Answers are grounded in retrieved chunks; this project still does not include agent orchestration or cloud services.
