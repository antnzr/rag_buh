# Kazakhstan Tax & Accounting RAG v1 Implementation Spec

## Summary
Build a backend-first RAG system for Kazakhstan tax and accounting research using local PDFs in `source-files/`, a host-run Python application, Dockerized PostgreSQL `18` with `pgvector`, `bge-m3:latest` for embeddings, and `llama3.1:8b` for grounded answer generation. v1 is Russian-first, conservative, citation-required, article-aware for legal text, and optimized for trusted internal use.

## Tech Stack
- Python `3.11`
- FastAPI + Uvicorn
- PostgreSQL `18`
- `pgvector` on PostgreSQL `18`
- SQLAlchemy `2.x` + Alembic
- Local Ollama-compatible runtime for LLM and embeddings
- PyMuPDF for PDF extraction
- `pytest` + `mypy`
- Docker Compose for database only

## Runtime Model
- Docker is used only for PostgreSQL in v1.
- The Python API runs directly on the host.
- Ollama runs directly on the host.
- `source-files/` is read from the host filesystem.
- PostgreSQL should be exposed on host `localhost:5432` for local development.

## Python Standards
- Use type hints throughout the codebase.
- All public functions and methods must have explicit type annotations.
- Use Pydantic models for API schemas and settings.
- Use SQLAlchemy `Mapped[...]` annotations for ORM models.
- Prefer `Enum`, `Literal`, `TypedDict`, and small dataclasses for domain types.
- Internal service boundaries should return typed objects, not loose dictionaries.
- Run `mypy` in development with practical strictness.

## Runtime and Dev Files
### `docker-compose.yml`
Required services:
- `postgres`
  - PostgreSQL `18`
  - `pgvector` installed
  - port `5432:5432`
  - persistent volume
  - healthcheck

Implementation rule:
- Do not leave the Postgres image strategy open.
- Use the official prebuilt image `pgvector/pgvector:0.8.2-pg18`.
- Include `docker/postgres/init.sql` to enable required extensions.

### `.env.example`
```env
APP_ENV=dev
APP_HOST=0.0.0.0
APP_PORT=8000

DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=rag_buh
DATABASE_USER=rag_buh
DATABASE_PASSWORD=rag_buh
DATABASE_URL=postgresql+psycopg://rag_buh:rag_buh@localhost:5432/rag_buh

OLLAMA_BASE_URL=http://localhost:11434
EMBED_MODEL=bge-m3:latest
ANSWER_MODEL=llama3.1:8b
FALLBACK_ANSWER_MODEL=qwen2.5:3b

SOURCE_FILES_DIR=/home/antoine/dev/ai/rag_buh/source-files
MAX_CONCURRENT_LLM_CALLS=3

TOP_K_VECTOR=20
TOP_K_KEYWORD=20
TOP_K_FINAL=10
PROMPT_TOP_CHUNKS=5

LOG_LEVEL=INFO
```

### `.python-version`
```text
3.11
```

### `requirements.txt`
```text
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.2
psycopg[binary]==3.2.1
pgvector==0.3.3
pydantic==2.9.2
pydantic-settings==2.5.2
python-multipart==0.0.9
pymupdf==1.24.10
httpx==0.27.2
orjson==3.10.7
pytest==8.3.3
pytest-asyncio==0.24.0
mypy==1.11.2
```

### Additional config
Add `config/titles.json` for curated titles:
```json
{
  "tax_codex": "Налоговый кодекс Республики Казахстан",
  "trudovoy_kodex": "Трудовой кодекс Республики Казахстан"
}
```

## Folder Structure
```text
rag_buh/
  app/
    api/
      routes/
        ingest.py
        documents.py
        query.py
        queries.py
    core/
      config.py
      logging.py
      prompts.py
      types.py
      limits.py
    db/
      session.py
      models.py
      migrations/
    schemas/
      ingest.py
      documents.py
      query.py
    services/
      ingest/
        scanner.py
        classifier.py
        extractor.py
        normalizer.py
        chunker.py
        embedder.py
      retrieval/
        keyword.py
        vector.py
        hybrid.py
        filters.py
      llm/
        client.py
        answer_generator.py
    utils/
      filenames.py
      checksums.py
  config/
    titles.json
  docker/
    postgres/
      init.sql
  source-files/
  tests/
    test_ingest.py
    test_retrieval.py
    test_query_api.py
  .env.example
  .python-version
  docker-compose.yml
  requirements.txt
  mypy.ini
  main.py
  plan.md
```

## Database Schema
### `documents`
- `id` UUID primary key
- `source_key` text not null
- `title` text not null
- `source_category` text not null
- `language` text not null
- `jurisdiction` text not null default `KZ`
- `file_path` text not null unique
- `file_name` text not null
- `checksum` text not null
- `document_date` date null
- `effective_date` date null
- `status` text not null
- `ingest_status` text not null
- `extraction_quality` text not null
- `canonical_url` text null
- `metadata_json` jsonb not null default `{}`
- `created_at` timestamptz not null
- `updated_at` timestamptz not null

Allowed values:
- `status`: `active`, `superseded`, `inactive`
- `ingest_status`: `pending`, `indexed`, `failed`, `skipped_duplicate`
- `extraction_quality`: `good`, `partial`, `poor`, `empty`

### `document_versions`
- `id` UUID primary key
- `source_key` text not null
- `document_id` UUID FK `documents.id`
- `previous_document_id` UUID null FK `documents.id`
- `version_kind` text not null
- `created_at` timestamptz not null

Allowed values:
- `version_kind`: `new_document`, `new_version`, `replacement`

### `chunks`
- `id` UUID primary key
- `document_id` UUID FK `documents.id`
- `chunk_index` integer not null
- `text` text not null
- `page_number` integer null
- `article_reference` text null
- `section_reference` text null
- `language` text not null
- `token_estimate` integer not null
- `fts` tsvector not null
- `embedding` vector(1024) not null
- `created_at` timestamptz not null

Indexes:
- GIN on `fts`
- HNSW on `embedding`
- btree on `document_id`

Vector policy:
- Default v1 dimension is `1024` for `bge-m3:latest`.
- Use cosine similarity consistently.
- If the local runtime reports a different dimension for `bge-m3:latest`, use that dimension before the first migration is finalized.
- After the initial migration, the dimension is schema-locked unless changed by a deliberate migration.

FTS policy:
- Generate `fts` with Russian text search config:
  - `to_tsvector('russian', coalesce(text, ''))`

### `ingest_runs`
- `id` UUID primary key
- `started_at` timestamptz not null
- `finished_at` timestamptz null
- `status` text not null
- `files_seen` integer not null
- `files_indexed` integer not null
- `files_skipped` integer not null
- `files_failed` integer not null
- `summary_json` jsonb not null default `{}`
- `triggered_by` text not null default `admin`

### `queries`
- `id` UUID primary key
- `session_id` text not null
- `question` text not null
- `language_preference` text null
- `tax_year` integer null
- `include_superseded` boolean not null default `false`
- `filters_json` jsonb not null default `{}`
- `answer_model` text not null
- `answer_text` text not null
- `uncertainty_flags` jsonb not null default `[]`
- `follow_up_question` text null
- `created_at` timestamptz not null

### `query_retrievals`
- `id` UUID primary key
- `query_id` UUID FK `queries.id`
- `chunk_id` UUID FK `chunks.id`
- `retrieval_source` text not null
- `raw_score` double precision not null
- `final_score` double precision not null
- `selected_for_prompt` boolean not null
- `created_at` timestamptz not null

Allowed values:
- `retrieval_source`: `vector`, `keyword`, `hybrid`

## File Naming and Lifecycle
Accepted filename pattern:
```text
<source_name>_<DD-MM-YYYY>.<language>.pdf
```

Examples:
- `tax_codex_18-07-2025.rus.pdf`
- `buh_finance_09-01-2026.rus.pdf`
- `trudovoy_kodex_07-04-2026.rus.pdf`

Parsing rules:
- `source_name` maps to `source_key`
- date maps to `document_date`
- language suffix maps to `language`

Ingest classification:
- same checksum as existing file: `duplicate_unchanged`
- same `source_key`, same `document_date`, different checksum: `replacement`
- same `source_key`, newer `document_date`, different checksum: `new_version`
- no matching `source_key`: `new_document`

Supersession rules:
- when a `new_version` is ingested, all earlier active documents with the same `source_key` become `superseded`
- when a `replacement` is ingested, the replaced same-date document becomes `superseded`
- retrieval excludes `superseded` documents by default unless `include_superseded=true`

Operational rule:
- removing a file from `source-files/` never deletes DB records

## Ingestion Pipeline
`POST /ingest/run` should:
1. Scan `source-files/` for PDFs.
2. Parse filename metadata.
3. Compute checksum.
4. Classify lifecycle state.
5. Create `ingest_runs` record.
6. Register or update `documents`.
7. Extract text with PyMuPDF.
8. Resolve `title` in this order:
   - extracted PDF metadata title if valid
   - extracted first-page heading if reliable
   - `config/titles.json` by `source_key`
   - fallback to `source_key`
9. Assign `source_category` in this order:
   - explicit source-key mapping
   - `classifier.py` heuristics using `source_key` and first-page text
   - fallback `other_official`, with warning logged for manual review
10. Grade extraction quality:
   - `good`
   - `partial`
   - `poor`
   - `empty`
11. If `empty`, mark document failed and stop processing it.
12. Normalize whitespace and repeated artifacts.
13. Detect page boundaries and article markers with heuristics.
14. Chunk text with article-aware logic:
   - if markers like `Статья <number>` are detected, prefer article-boundary splits
   - article-based chunks may be smaller, typically `200-400` words
   - if article structure is not detected, fall back to word-count chunking
   - fallback chunk target: `600-900` words with `80-120` overlap
15. Generate embeddings with `bge-m3:latest`.
16. Store chunks and vectors.
17. Mark document `indexed`.
18. Apply supersession updates for prior versions.
19. Finalize ingest counters.

Defaults:
- no OCR in first cut
- low-quality extraction is logged for manual review

## Retrieval Strategy
Language policy for v1:
- The initial corpus is treated as Russian-language for retrieval purposes.
- PostgreSQL full-text search uses Russian configuration.
- `language_preference` does not alter retrieval configuration in v1.
- `language_preference` remains in the API for forward compatibility and later answer-language control.
- Non-Russian corpus support is out of scope for v1.

Per query:
1. Normalize question text.
2. Apply request filters only if explicitly provided.
3. Exclude `superseded` documents unless `include_superseded=true`.
4. Generate query embedding with `bge-m3:latest`.
5. Run vector retrieval.
6. Run keyword retrieval using Russian FTS config.
7. Merge candidates.
8. Apply filters:
   - `source_category`
   - `language`
   - `document_date` or `tax_year`
   - `jurisdiction`
9. Compute final score:
   - vector `0.55`
   - keyword `0.30`
   - metadata/date relevance `0.15`
10. When multiple matching chunks come from the same `source_key`, prefer the chunk from the latest eligible `document_date`.
11. Select top `8-12` chunks.
12. Send top `4-6` chunks to answer generation.

Guardrails:
- prefer exact article hits
- prefer latest eligible version within the same `source_key`
- penalize cross-category mismatches
- penalize stale documents when date context matters

## Prompt and Answer Policy
The answer model must:
- answer only from supplied evidence
- cite every material claim
- not invent thresholds, penalties, or exceptions
- distinguish source support from inference
- ask a follow-up if facts are missing
- say clearly when evidence is insufficient

Output payload:
- `answer`
- `citations`
- `uncertainty_flags`
- `follow_up_question`

Language behavior:
- user-facing answer defaults to Russian
- source snippets preserve original text exactly

## Concurrency and Safety
- Add a process-local `asyncio.Semaphore` around answer generation.
- Default `MAX_CONCURRENT_LLM_CALLS=3`.
- Apply the limiter to `/query` so one bad loop cannot saturate Ollama.
- If the limiter queue is full for too long, return a controlled `429` or `503` response with a retry message.

## API Contracts
### `POST /ingest/run`
Request:
```json
{}
```

Response:
```json
{
  "ingest_run_id": "uuid",
  "status": "completed",
  "files_seen": 3,
  "files_indexed": 2,
  "files_skipped": 1,
  "files_failed": 0,
  "documents": [
    {
      "file_name": "tax_codex_18-07-2025.rus.pdf",
      "classification": "new_version",
      "source_category": "tax_code",
      "title": "Налоговый кодекс Республики Казахстан",
      "ingest_status": "indexed"
    }
  ]
}
```

### `GET /documents`
Query params:
- `status`
- `source_category`
- `language`

Response:
```json
{
  "items": [
    {
      "id": "uuid",
      "source_key": "tax_codex",
      "title": "Налоговый кодекс Республики Казахстан",
      "source_category": "tax_code",
      "file_name": "tax_codex_18-07-2025.rus.pdf",
      "document_date": "2025-07-18",
      "status": "active",
      "ingest_status": "indexed",
      "extraction_quality": "good"
    }
  ]
}
```

### `POST /query`
Request:
```json
{
  "question": "Какая ставка и порог по НДС?",
  "session_id": "session-123",
  "tax_year": 2025,
  "source_category": "tax_code",
  "language_preference": "ru",
  "include_superseded": false
}
```

Response:
```json
{
  "query_id": "uuid",
  "answer": "Краткий ответ...",
  "citations": [
    {
      "document_id": "uuid",
      "title": "Налоговый кодекс Республики Казахстан",
      "file_name": "tax_codex_18-07-2025.rus.pdf",
      "snippet": "....",
      "page_number": 12,
      "article_reference": "Статья 82",
      "document_date": "2025-07-18"
    }
  ],
  "uncertainty_flags": [],
  "follow_up_question": null,
  "retrieved_sources": [
    {
      "document_id": "uuid",
      "score": 0.91
    }
  ]
}
```

Validation:
- `question` required, max `4000`
- `session_id` required, max `255`
- `language_preference`: `ru`, `kk`, `en`
- `source_category` optional enum
- `tax_year` optional, `>= 2000`
- `include_superseded` optional boolean, default `false`

### `GET /queries/{query_id}`
Response:
```json
{
  "query_id": "uuid",
  "question": "....",
  "answer": "....",
  "filters": {
    "tax_year": 2025,
    "include_superseded": false
  },
  "retrieval_candidates": [
    {
      "chunk_id": "uuid",
      "retrieval_source": "hybrid",
      "final_score": 0.91,
      "selected_for_prompt": true
    }
  ]
}
```

## Source Category Mapping
Fixed enum for v1:
- `tax_code`
- `finance_guidance`
- `labor_code`
- `tax_guidance`
- `accounting_guidance`
- `other_official`

Primary mappings:
- `tax_codex` -> `tax_code`
- `buh_finance` -> `finance_guidance`
- `trudovoy_kodex` -> `labor_code`

Fallback classification:
- use `classifier.py` keyword heuristics over `source_key` and first-page text
- log all `other_official` assignments for manual review

## Local Runbook
1. Copy `.env.example` to `.env`
2. Build and start PostgreSQL `18` with `docker compose up -d`
3. Install Python dependencies on the host from `requirements.txt`
4. Run migrations from the host, including enabling `vector`
5. Start the API on the host
6. Call `POST /ingest/run`
7. Query `POST /query`

## Testing Plan
### Unit
- filename parsing
- checksum classification
- title resolution order
- source-category fallback classification
- article-aware chunking
- Russian FTS generation
- prompt assembly

### Integration
- `POST /ingest/run` indexes current PDFs
- `GET /documents` returns extracted or mapped titles
- `POST /query` returns citations
- `POST /query` respects concurrency limit
- `GET /queries/{id}` returns audit trail

### Acceptance
- VAT question from `tax_codex`
- accounting question from `buh_finance`
- labor/payroll question from `trudovoy_kodex`
- latest version is chosen when same `source_key` has multiple versions
- unsupported question returns uncertainty or clarification instead of fabrication

## Implementation Phases
### Phase 1
- create project structure
- add `.python-version`, `requirements.txt`, `.env.example`, `docker-compose.yml`, `docker/postgres/init.sql`, `mypy.ini`, `config/titles.json`
- configure FastAPI, SQLAlchemy, Alembic, PostgreSQL `18`, `pgvector`

### Phase 2
- implement scan, filename parsing, checksuming, DB registration
- implement title resolution and source-category classification
- implement PDF extraction and quality grading
- implement article-aware chunking and metadata capture

### Phase 3
- implement `bge-m3:latest` embeddings
- persist chunk vectors and Russian FTS
- add keyword and vector retrieval

### Phase 4
- implement hybrid scoring, latest-version preference, filter logic, prompt assembly
- add `/query` concurrency limiter
- connect `llama3.1:8b`
- expose `/query` and audit persistence

### Phase 5
- benchmark with real corpus questions
- tune chunking, score weights, and prompt wording
- harden supersession and failure behavior

## Assumptions and Defaults
- v1 uses local models only.
- v1 application services run directly on the host.
- v1 uses Docker only for PostgreSQL.
- PDFs are mostly text-native.
- Russian is the primary answer language.
- `bge-m3:latest` is intentionally chosen over lighter embeddings because retrieval quality matters more than minimum footprint.
- Python code is typed throughout.
- PostgreSQL `18` is a hard requirement.
- No auth layer in the first implementation.
