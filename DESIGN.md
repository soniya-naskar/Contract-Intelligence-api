# Design (≤2 pages)

## Architecture
- FastAPI service with SQLite storage for metadata & full text.
- Documents chunked into overlapping char windows (1k chars, 200 overlap).
- Retrieval uses embeddings + FAISS when available for semantic search; else TF-IDF fallback.
- LLM (OpenAI) may be used to synthesize answers from retrieved snippets; fallback to sentence-transformers for embeddings and naive join for synthesis.

## Data model
- documents table: id, filename, metadata (json), text (full extracted text).

## Chunking rationale
- 1000-char chunks maintain clause coherence while being efficient for embeddings and vector indices.
- 200-char overlap reduces split-clause misses.

## Security notes
- Use API_KEY for demo auth; production should use OAuth2/JWT and TLS.
- Redact PII from logs and responses when required.
- Use proper storage encryption and access controls in production.
