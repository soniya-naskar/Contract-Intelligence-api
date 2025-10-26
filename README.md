# Contract Intelligence API - Complete

This repository is an expanded version of the Contract Intelligence prototype with optional LLM support, API key authentication, FAISS embedding retrieval, CI, and more tests.

## Features
- Ingest PDFs, extract text, store metadata.
- Structured field extraction (heuristics) via `/extract`.
- RAG-style QA via `/ask` with optional LLM synthesis (`synthesize=true`).
- Rule-based audit endpoint `/audit` to flag risky clauses.
- SSE streaming endpoint `/ask/stream`.
- Simple API key protection (set `API_KEY` env var).
- Optional OpenAI embeddings + ChatCompletion integration (set `OPENAI_API_KEY`).
- Fallback to sentence-transformers + FAISS if OpenAI not configured.

## Quick start (local)
Requirements: Docker & docker-compose

1. Copy `.env.example` to `.env` and set `API_KEY` and optionally `OPENAI_API_KEY`.
2. Build & run:
```bash
docker compose up --build
```
3. Open Swagger UI: http://localhost:8000/docs

### Sample public PDFs used in the assignment (non-proprietary)
- https://www.sec.gov/Archives/edgar/data/320193/000032019322000070/a10-k2022.pdf (Apple 10-K — sample T&Cs sections)
- https://www.gnu.org/licenses/gpl-3.0.pdf (GPL v3 license — example of clauses)
- https://www.adobe.com/content/dam/cc/en/terms/pdfs/en_eula.pdf (Adobe EULA — example commercial terms)

(These are only sample public documents; do not include proprietary contracts.)

## Endpoints & example curls
- Ingest:
```bash
curl -X POST -H "x-api-key: $API_KEY" -F "files=@./samples/sample1.pdf" http://localhost:8000/ingest
```
- Extract:
```bash
curl -X POST -H "Content-Type: application/json" -H "x-api-key: $API_KEY" -d '{"document_id":"<id>"}' http://localhost:8000/extract
```
- Ask (synthesized answer using LLM if enabled):
```bash
curl -X POST -H "Content-Type: application/json" -H "x-api-key: $API_KEY" -d '{"question":"Does the contract auto-renew?","synthesize":true}' http://localhost:8000/ask
```
- Audit:
```bash
curl -X POST -H "Content-Type: application/json" -H "x-api-key: $API_KEY" -d '{"document_id":"<id>"}' http://localhost:8000/audit
```

## Design & trade-offs
See `DESIGN.md` for architecture, chunking rationale, fallback behaviors, and security notes.

