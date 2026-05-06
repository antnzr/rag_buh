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

## Models

Default runtime models:

- embedding model: `bge-m3:latest`
- answer model: `llama3.1:8b`
- fallback answer model: `qwen2.5:3b`

These defaults are configured in [.env.example](/home/antoine/dev/ai/rag_buh/.env.example) and can be overridden through environment variables.

## Hardware notes

This project is designed for local or self-hosted inference through Ollama, so the practical hardware requirement is driven mostly by the answer model.

- `bge-m3:latest` is used for embeddings and is usually not the main hardware bottleneck.
- `llama3.1:8b` gives better answer quality, but it benefits from a machine with enough RAM or VRAM to run 8B-class models comfortably.
- `qwen2.5:3b` is kept as a lighter fallback when hardware is more constrained.

Recommended guidance:

- for development and light testing, a modern CPU machine with solid system RAM can work
- for a smoother experience, especially during repeated queries, a GPU-enabled Ollama host is preferable
- if the host struggles with `llama3.1:8b`, switch to a smaller answer model in `.env`

## Tested on

Tested on the following laptop setup:

- OS: Fedora Linux 43, kernel `6.19.14-200.fc43.x86_64`
- CPU: 11th Gen Intel Core i5-11300H @ `3.10GHz`
- RAM: `16 GiB`
- Swap: `8 GiB`
- GPU: NVIDIA GeForce GTX 1650 with `4 GiB` VRAM
- NVIDIA driver: `580.142`
- CUDA version reported by `nvidia-smi`: `13.0`

On this hardware, the project is suitable for development and local experimentation, but larger answer models may still be the main performance constraint.

## Docker quick start

1. Copy `.env.example` to `.env` and adjust values as needed.
2. Make sure Ollama is running on the host on port `11434`.
3. Start the stack with `docker compose up --build -d`.
4. Run migrations inside the app container.
5. Call the API on `http://localhost:8000`.

The Docker stack uses `OLLAMA_BASE_URL_DOCKER` and an `ollama-proxy` sidecar so the app container can reach host Ollama even when Ollama is only bound to `127.0.0.1` on Linux.

Migration command:

```bash
docker compose exec app alembic upgrade head
```

Logs:

```bash
docker compose logs -f app
```

Stop:

```bash
docker compose down
```

## Docker troubleshooting

If the API starts but query or ingest endpoints fail with `Ollama request failed ... All connection attempts failed`, the most common cause is host Ollama reachability.

This compose setup forwards host `127.0.0.1:11434` through the `ollama-proxy` service to `host.docker.internal:11435`, which is what the app container uses by default.

Useful checks:

```bash
docker compose logs -f ollama-proxy
docker compose exec app python -c "import os; print(os.environ['OLLAMA_BASE_URL'])"
```

If your host already exposes Ollama on a different address or port, override `OLLAMA_BASE_URL_DOCKER` in `.env`.

## Local development without Docker

1. Copy `.env.example` to `.env` and adjust values as needed.
2. Start PostgreSQL with `docker compose up -d postgres`.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run `alembic upgrade head`.
5. Start the API with `uvicorn main:app --reload`.

## Main endpoints

- `POST /ingest/run` to index local PDFs from `source-files/`
- `GET /documents` to inspect indexed document metadata
- `POST /query` to run grounded retrieval and answer generation
- `GET /queries/{query_id}` to inspect retrieval candidates for a saved query

## Notes for publishing

- `.env` is intentionally ignored; commit `.env.example` instead.
- The sample PDFs in `source-files/` should only be published if you are comfortable sharing them.
- In Docker mode the app connects to PostgreSQL through the `postgres` service and to Ollama through `OLLAMA_BASE_URL_DOCKER`.

## Test query

```sh
 curl -X POST http://127.0.0.1:8000/query \
                                           -H "Content-Type: application/json" \
                                           -d '{
                                         "question": "Какая ставка и порог по НДС в Казахстане?",
                                         "session_id": "test-session-1",
                                         "tax_year": 2025,
                                         "source_category": "tax_code",
                                         "language_preference": "ru",
                                         "include_superseded": false
                                       }'
```
