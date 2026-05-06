from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Query, QueryRetrieval
from app.db.session import get_db
from app.schemas.query import QueryAuditResponse, QueryRetrievalCandidate

router = APIRouter(prefix="/queries", tags=["queries"])


@router.get("/{query_id}", response_model=QueryAuditResponse)
def get_query_audit(query_id: str, db: Session = Depends(get_db)) -> QueryAuditResponse:
    query = db.get(Query, query_id)
    if query is None:
        raise HTTPException(status_code=404, detail="Query not found.")

    retrievals = db.execute(
        select(QueryRetrieval).where(QueryRetrieval.query_id == query.id).order_by(QueryRetrieval.final_score.desc())
    ).scalars().all()
    return QueryAuditResponse(
        query_id=str(query.id),
        question=query.question,
        answer=query.answer_text,
        filters=query.filters_json,
        retrieval_candidates=[
            QueryRetrievalCandidate(
                chunk_id=str(item.chunk_id),
                retrieval_source=item.retrieval_source,
                final_score=item.final_score,
                selected_for_prompt=item.selected_for_prompt,
            )
            for item in retrievals
        ],
    )
