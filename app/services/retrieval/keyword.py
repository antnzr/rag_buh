from __future__ import annotations

from sqlalchemy import Select, desc, func, select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document
from app.services.retrieval.filters import apply_document_filters


def keyword_search(
    db: Session,
    question: str,
    limit: int,
    source_category: str | None,
    language: str | None,
    tax_year: int | None,
    include_superseded: bool,
) -> list[tuple[Chunk, Document, float]]:
    ts_query = func.plainto_tsquery("russian", question)
    rank = func.ts_rank_cd(Chunk.fts, ts_query)
    stmt: Select[tuple[Chunk, Document, float]] = (
        select(Chunk, Document, rank.label("rank"))
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.fts.op("@@")(ts_query))
        .order_by(desc("rank"))
        .limit(limit)
    )
    stmt = apply_document_filters(stmt, source_category, language, tax_year, include_superseded)
    rows = db.execute(stmt).all()
    return [(chunk, document, float(rank_value)) for chunk, document, rank_value in rows]
