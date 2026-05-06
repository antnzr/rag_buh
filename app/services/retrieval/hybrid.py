from __future__ import annotations

from collections import defaultdict
from datetime import date

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.types import RetrievedChunk, RetrievalSource, SourceCategory
from app.db.models import Chunk, Document
from app.services.ingest.embedder import EmbeddingService
from app.services.retrieval.keyword import keyword_search
from app.services.retrieval.vector import vector_search


def _date_bonus(document_date: date | None, tax_year: int | None) -> float:
    if document_date is None:
        return 0.0
    if tax_year is None:
        return 0.1
    return 0.15 if document_date.year <= tax_year else -0.2


async def hybrid_search(
    db: Session,
    embedding_service: EmbeddingService,
    question: str,
    source_category: str | None,
    tax_year: int | None,
    include_superseded: bool,
) -> list[RetrievedChunk]:
    settings = get_settings()
    [query_embedding] = await embedding_service.embed_texts([question])
    vector_rows = vector_search(
        db,
        query_embedding,
        settings.top_k_vector,
        source_category,
        "rus",
        tax_year,
        include_superseded,
    )
    keyword_rows = keyword_search(
        db,
        question,
        settings.top_k_keyword,
        source_category,
        "rus",
        tax_year,
        include_superseded,
    )

    merged: dict[str, dict[str, object]] = defaultdict(dict)
    for chunk, document, distance in vector_rows:
        merged[str(chunk.id)].update(
            {
                "chunk": chunk,
                "document": document,
                "vector_score": max(0.0, 1.0 - distance),
                "retrieval_source": RetrievalSource.VECTOR,
            }
        )
    for chunk, document, rank in keyword_rows:
        payload = merged[str(chunk.id)]
        payload.setdefault("chunk", chunk)
        payload.setdefault("document", document)
        payload["keyword_score"] = rank
        payload["retrieval_source"] = RetrievalSource.HYBRID

    scored: list[RetrievedChunk] = []
    for payload in merged.values():
        chunk = payload["chunk"]
        document = payload["document"]
        vector_score = float(payload.get("vector_score", 0.0))
        keyword_score = float(payload.get("keyword_score", 0.0))
        final_score = (vector_score * 0.55) + (keyword_score * 0.30) + _date_bonus(document.document_date, tax_year)
        scored.append(
            RetrievedChunk(
                chunk_id=str(chunk.id),
                document_id=str(document.id),
                text=chunk.text,
                title=document.title,
                file_name=document.file_name,
                page_number=chunk.page_number,
                article_reference=chunk.article_reference,
                document_date=document.document_date,
                source_key=document.source_key,
                source_category=SourceCategory(document.source_category),
                score=final_score,
                retrieval_source=payload.get("retrieval_source", RetrievalSource.HYBRID),
            )
        )

    latest_dates: dict[str, date] = {}
    for item in scored:
        current = latest_dates.get(item.source_key)
        item_date = item.document_date or date.min
        if current is None or item_date > current:
            latest_dates[item.source_key] = item_date

    filtered = [
        item for item in scored if (item.document_date or date.min) == latest_dates.get(item.source_key, date.min)
    ]
    filtered.sort(key=lambda item: item.score, reverse=True)
    return filtered[: settings.top_k_final]
