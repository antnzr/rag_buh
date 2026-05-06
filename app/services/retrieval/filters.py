from __future__ import annotations

from datetime import date

from sqlalchemy import Select

from app.db.models import Chunk, Document


def apply_document_filters(
    query: Select[tuple[Chunk, Document]],
    source_category: str | None,
    language: str | None,
    tax_year: int | None,
    include_superseded: bool,
) -> Select[tuple[Chunk, Document]]:
    if source_category:
        query = query.where(Document.source_category == source_category)
    if language:
        query = query.where(Document.language == language)
    if tax_year:
        tax_year_end = date(tax_year, 12, 31)
        query = query.where(Document.document_date.is_not(None))
        query = query.where(Document.document_date <= tax_year_end)
    if not include_superseded:
        query = query.where(Document.status != "superseded")
    return query
