from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import QueryServices, get_query_services
from app.db.models import Query, QueryRetrieval
from app.db.session import get_db
from app.schemas.query import Citation, QueryRequest, QueryResponse, RetrievedSource
from app.services.retrieval.hybrid import hybrid_search

router = APIRouter(prefix="/query", tags=["query"])


@router.post("", response_model=QueryResponse)
async def run_query(
    request: QueryRequest,
    db: Session = Depends(get_db),
    services: QueryServices = Depends(get_query_services),
) -> QueryResponse:
    retrieved_chunks = await hybrid_search(
        db,
        services.embedding_service,
        request.question,
        request.source_category,
        request.tax_year,
        request.include_superseded,
    )
    if not retrieved_chunks:
        raise HTTPException(status_code=404, detail="No supporting documents found for the question.")

    answer = await services.answer_generator.generate(request.question, retrieved_chunks)
    query = Query(
        session_id=request.session_id,
        question=request.question,
        language_preference=request.language_preference,
        tax_year=request.tax_year,
        include_superseded=request.include_superseded,
        filters_json={
            "source_category": request.source_category,
            "tax_year": request.tax_year,
            "include_superseded": request.include_superseded,
        },
        answer_model=services.settings.answer_model,
        answer_text=answer,
        uncertainty_flags=[],
        follow_up_question=None,
    )
    db.add(query)
    db.flush()

    for index, chunk in enumerate(retrieved_chunks):
        db.add(
            QueryRetrieval(
                query_id=query.id,
                chunk_id=uuid.UUID(chunk.chunk_id),
                retrieval_source=chunk.retrieval_source.value,
                raw_score=chunk.score,
                final_score=chunk.score,
                selected_for_prompt=index < services.settings.prompt_top_chunks,
            )
        )

    db.commit()
    db.refresh(query)

    citations = [
        Citation(
            document_id=chunk.document_id,
            title=chunk.title,
            file_name=chunk.file_name,
            snippet=chunk.text[:500],
            page_number=chunk.page_number,
            article_reference=chunk.article_reference,
            document_date=chunk.document_date,
        )
        for chunk in retrieved_chunks[: services.settings.prompt_top_chunks]
    ]
    return QueryResponse(
        query_id=str(query.id),
        answer=answer,
        citations=citations,
        uncertainty_flags=[],
        follow_up_question=None,
        retrieved_sources=[
            RetrievedSource(document_id=chunk.document_id, score=chunk.score) for chunk in retrieved_chunks
        ],
    )
