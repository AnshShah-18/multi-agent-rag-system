"use client";

import { FormEvent, useState } from "react";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type Citation = {
  document_id: string;
  filename: string;
  chunk_id: number;
  score: number;
};

type RetrievedChunk = Citation & {
  chunk_text: string;
};

type QueryResponse = {
  answer?: string;
  retrieved_chunks: RetrievedChunk[];
  citations: Citation[];
};

function normalizeQueryResponse(data: unknown): QueryResponse {
  const response = data as Partial<QueryResponse>;

  return {
    answer: typeof response.answer === "string" ? response.answer : "",
    retrieved_chunks: Array.isArray(response.retrieved_chunks)
      ? response.retrieved_chunks
      : [],
    citations: Array.isArray(response.citations) ? response.citations : [],
  };
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [question, setQuestion] = useState("");
  const [uploadStatus, setUploadStatus] = useState("");
  const [queryStatus, setQueryStatus] = useState("");
  const [queryResult, setQueryResult] = useState<QueryResponse | null>(null);
  const [error, setError] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isQuerying, setIsQuerying] = useState(false);

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setUploadStatus("");

    if (!file) {
      setError("Choose a .txt file first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setIsUploading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/upload`, {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail ?? "Upload failed.");
      }

      setUploadStatus(`Stored ${data.chunks_stored} chunks from ${data.filename}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  async function handleQuery(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setQueryResult(null);
    setQueryStatus("");

    if (!question.trim()) {
      setError("Enter a question.");
      return;
    }

    setIsQuerying(true);
    setQueryStatus("Generating answer...");
    try {
      const response = await fetch(`${API_BASE_URL}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await response.json();
      console.log("Query API response:", data);

      if (!response.ok) {
        throw new Error(data.detail ?? "Query failed.");
      }

      setQueryResult(normalizeQueryResponse(data));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed.");
    } finally {
      setIsQuerying(false);
      setQueryStatus("");
    }
  }

  return (
    <main className="shell">
      <section className="intro">
        <p className="eyebrow">Phase 1</p>
        <h1>Local Technical Document RAG</h1>
        <p>
          Upload text documents, ask a question, and get a grounded local answer
          with retrieved chunks and citations.
        </p>
      </section>

      <section className="workspace">
        <form className="panel" onSubmit={handleUpload}>
          <h2>Upload</h2>
          <label htmlFor="document">Technical document (.txt)</label>
          <input
            id="document"
            type="file"
            accept=".txt,text/plain"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
          <button type="submit" disabled={isUploading}>
            {isUploading ? "Uploading..." : "Upload document"}
          </button>
          {uploadStatus && <p className="success">{uploadStatus}</p>}
        </form>

        <form className="panel" onSubmit={handleQuery}>
          <h2>Ask</h2>
          <label htmlFor="question">Question</label>
          <textarea
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="What does the document say about deployment?"
            rows={5}
          />
          <button type="submit" disabled={isQuerying}>
            {isQuerying ? "Generating answer..." : "Ask question"}
          </button>
          {queryStatus && <p className="status">{queryStatus}</p>}
        </form>
      </section>

      {error && <p className="error">{error}</p>}

      {queryResult && (
        <section className="results">
          <div className="resultsHeader">
            <h2>Generated Answer</h2>
            <span>{queryResult.retrieved_chunks.length} chunks</span>
          </div>

          <div className="answer">
            <p>
              {queryResult.answer?.trim() ||
                "No generated answer was returned. Check the backend logs for Ollama errors."}
            </p>
          </div>

          <h3>Retrieved Context</h3>

          {queryResult.retrieved_chunks.length > 0 ? (
            queryResult.retrieved_chunks.map((chunk, index) => (
              <article className="chunk" key={`${chunk.document_id}-${chunk.chunk_id}-${index}`}>
                <div className="citation">
                  <strong>{chunk.filename}</strong>
                  <span>Chunk {chunk.chunk_id}</span>
                  <span>Score {chunk.score.toFixed(3)}</span>
                </div>
                <p>{chunk.chunk_text}</p>
              </article>
            ))
          ) : (
            <p className="empty">No retrieved chunks were returned.</p>
          )}

          <h3>Citations</h3>
          {queryResult.citations.length > 0 ? (
            <ul className="citations">
              {queryResult.citations.map((citation, index) => (
                <li key={`${citation.document_id}-${citation.chunk_id}-${index}`}>
                  {citation.filename}, chunk {citation.chunk_id}, score{" "}
                  {citation.score.toFixed(3)}
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty">No citations were returned.</p>
          )}
        </section>
      )}
    </main>
  );
}
