from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document
from app.db.session import get_db
from app.schemas.documents import DocumentItem, DocumentsResponse

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentsResponse)
def list_documents(
    status: str | None = Query(default=None),
    source_category: str | None = Query(default=None),
    language: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DocumentsResponse:
    stmt = select(Document).order_by(Document.created_at.desc())
    if status:
        stmt = stmt.where(Document.status == status)
    if source_category:
        stmt = stmt.where(Document.source_category == source_category)
    if language:
        stmt = stmt.where(Document.language == language)

    documents = db.execute(stmt).scalars().all()
    return DocumentsResponse(
        items=[
            DocumentItem(
                id=str(document.id),
                source_key=document.source_key,
                title=document.title,
                source_category=document.source_category,
                file_name=document.file_name,
                document_date=document.document_date,
                status=document.status,
                ingest_status=document.ingest_status,
                extraction_quality=document.extraction_quality,
            )
            for document in documents
        ]
    )
