from __future__ import annotations

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document
from app.services.retrieval.filters import apply_document_filters


def vector_search(
    db: Session,
    query_embedding: list[float],
    limit: int,
    source_category: str | None,
    language: str | None,
    tax_year: int | None,
    include_superseded: bool,
) -> list[tuple[Chunk, Document, float]]:
    stmt: Select[tuple[Chunk, Document, float]] = (
        select(Chunk, Document, Chunk.embedding.cosine_distance(query_embedding).label("distance"))
        .join(Document, Document.id == Chunk.document_id)
        .order_by("distance")
        .limit(limit)
    )
    stmt = apply_document_filters(stmt, source_category, language, tax_year, include_superseded)
    rows = db.execute(stmt).all()
    return [(chunk, document, float(distance)) for chunk, document, distance in rows]
