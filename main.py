from __future__ import annotations

from fastapi import FastAPI

from app.api.routes.documents import router as documents_router
from app.api.routes.ingest import router as ingest_router
from app.api.routes.queries import router as queries_router
from app.api.routes.query import router as query_router
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(title="Kazakhstan Tax & Accounting RAG")
app.include_router(ingest_router)
app.include_router(documents_router)
app.include_router(query_router)
app.include_router(queries_router)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
