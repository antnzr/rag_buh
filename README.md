# rag_buh

Backend-first RAG service for Kazakhstan tax and accounting research over local Russian-language source PDFs.

## What it does

- indexes local PDF source documents into PostgreSQL with `pgvector`
- combines vector and keyword retrieval for grounded question answering
- generates citation-backed answers through an Ollama-compatible LLM runtime
- exposes FastAPI endpoints for ingestion, querying, and query audit inspection

## Stack

- Python 3.11
- FastAPI
- SQLAlchemy + Alembic
- PostgreSQL 18 + `pgvector`
- Ollama-compatible embedding and generation models

## Quick start

1. Copy `.env.example` to `.env` and adjust values as needed.
2. Start PostgreSQL with `docker compose up -d`.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run migrations.
5. Start the API with `uvicorn main:app --reload`.

## Main endpoints

- `POST /ingest/run` to index local PDFs from `source-files/`
- `GET /documents` to inspect indexed document metadata
- `POST /query` to run grounded retrieval and answer generation
- `GET /queries/{query_id}` to inspect retrieval candidates for a saved query

## Notes for publishing

- `.env` is intentionally ignored; commit `.env.example` instead.
- The sample PDFs in `source-files/` should only be published if you are comfortable sharing them.
