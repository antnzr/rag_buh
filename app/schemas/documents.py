from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class DocumentItem(BaseModel):
    id: str
    source_key: str
    title: str
    source_category: str
    file_name: str
    document_date: date | None
    status: str
    ingest_status: str
    extraction_quality: str


class DocumentsResponse(BaseModel):
    items: list[DocumentItem]
