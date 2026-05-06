from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.core.types import LanguagePreference


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(min_length=1, max_length=255)
    tax_year: int | None = Field(default=None, ge=2000)
    source_category: str | None = None
    language_preference: LanguagePreference | None = None
    include_superseded: bool = False


class Citation(BaseModel):
    document_id: str
    title: str
    file_name: str
    snippet: str
    page_number: int | None
    article_reference: str | None
    document_date: date | None


class RetrievedSource(BaseModel):
    document_id: str
    score: float


class QueryResponse(BaseModel):
    query_id: str
    answer: str
    citations: list[Citation]
    uncertainty_flags: list[str]
    follow_up_question: str | None
    retrieved_sources: list[RetrievedSource]


class QueryRetrievalCandidate(BaseModel):
    chunk_id: str
    retrieval_source: str
    final_score: float
    selected_for_prompt: bool


class QueryAuditResponse(BaseModel):
    query_id: str
    question: str
    answer: str
    filters: dict[str, object]
    retrieval_candidates: list[QueryRetrievalCandidate]
