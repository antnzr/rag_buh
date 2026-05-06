from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import IngestServices, get_ingest_embedding_service
from app.db.session import get_db
from app.schemas.ingest import IngestRunResponse
from app.services.ingest.pipeline import run_ingest

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/run", response_model=IngestRunResponse)
async def ingest_documents(
    db: Session = Depends(get_db),
    ingest_services: IngestServices = Depends(get_ingest_embedding_service),
) -> IngestRunResponse:
    return await run_ingest(
        db,
        ingest_services.settings,
        ingest_services.embedding_service,
    )
