from __future__ import annotations

from pydantic import BaseModel


class IngestDocumentResult(BaseModel):
    file_name: str
    classification: str
    source_category: str
    title: str
    ingest_status: str


class IngestRunResponse(BaseModel):
    ingest_run_id: str
    status: str
    files_seen: int
    files_indexed: int
    files_skipped: int
    files_failed: int
    documents: list[IngestDocumentResult]
