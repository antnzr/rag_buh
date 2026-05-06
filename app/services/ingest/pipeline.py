from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.types import DocumentStatus, ExtractionQuality, IngestStatus, SourceCategory, VersionKind
from app.db.models import Chunk, Document, DocumentVersion, IngestRun
from app.schemas.ingest import IngestDocumentResult, IngestRunResponse
from app.services.ingest.chunker import build_chunks
from app.services.ingest.classifier import classify_source, load_titles_map, resolve_title
from app.services.ingest.embedder import EmbeddingService
from app.services.ingest.extractor import extract_pdf
from app.services.ingest.normalizer import normalize_text
from app.services.ingest.scanner import scan_pdf_files
from app.utils.checksums import sha256_for_file
from app.utils.filenames import parse_source_filename

LOGGER = logging.getLogger(__name__)


def _grade_extraction(pages: list[str]) -> ExtractionQuality:
    non_empty_pages = [page for page in pages if page.strip()]
    if not non_empty_pages:
        return ExtractionQuality.EMPTY
    words = sum(len(page.split()) for page in non_empty_pages)
    avg = words / len(non_empty_pages)
    if avg >= 80:
        return ExtractionQuality.GOOD
    if avg >= 30:
        return ExtractionQuality.PARTIAL
    return ExtractionQuality.POOR


def _classify_document(db: Session, source_key: str, document_date: datetime.date | None, checksum: str) -> tuple[VersionKind, Document | None]:
    existing_by_checksum = db.execute(select(Document).where(Document.checksum == checksum)).scalar_one_or_none()
    if existing_by_checksum is not None:
        return VersionKind.NEW_DOCUMENT, existing_by_checksum

    same_source = db.execute(
        select(Document)
        .where(Document.source_key == source_key)
        .order_by(Document.document_date.desc().nullslast(), Document.created_at.desc())
    ).scalars().all()

    if not same_source:
        return VersionKind.NEW_DOCUMENT, None

    same_date = next((doc for doc in same_source if doc.document_date == document_date), None)
    if same_date is not None:
        return VersionKind.REPLACEMENT, same_date

    latest = same_source[0]
    return VersionKind.NEW_VERSION, latest


def _supersede_prior_documents(db: Session, document: Document, version_kind: VersionKind, previous_document: Document | None) -> None:
    if version_kind == VersionKind.NEW_DOCUMENT:
        return

    if previous_document is not None:
        previous_document.status = DocumentStatus.SUPERSEDED.value

    if version_kind == VersionKind.NEW_VERSION:
        prior_documents = db.execute(
            select(Document).where(
                and_(
                    Document.source_key == document.source_key,
                    Document.id != document.id,
                    Document.status == DocumentStatus.ACTIVE.value,
                )
            )
        ).scalars().all()
        for prior in prior_documents:
            prior.status = DocumentStatus.SUPERSEDED.value


async def run_ingest(db: Session, settings: Settings, embedding_service: EmbeddingService) -> IngestRunResponse:
    pdf_files = scan_pdf_files(settings.source_files_dir)
    titles_map = load_titles_map(settings.titles_path)
    run = IngestRun(status="running", files_seen=len(pdf_files))
    db.add(run)
    db.commit()
    db.refresh(run)

    results: list[IngestDocumentResult] = []
    for pdf_path in pdf_files:
        try:
            parsed = parse_source_filename(pdf_path)
            checksum = sha256_for_file(pdf_path)
            version_kind, previous_document = _classify_document(db, parsed.source_key, parsed.document_date, checksum)
            if previous_document is not None and previous_document.checksum == checksum:
                run.files_skipped += 1
                results.append(
                    IngestDocumentResult(
                        file_name=parsed.file_name,
                        classification="duplicate_unchanged",
                        source_category=previous_document.source_category,
                        title=previous_document.title,
                        ingest_status=IngestStatus.SKIPPED_DUPLICATE.value,
                    )
                )
                continue

            extracted = extract_pdf(pdf_path)
            normalized_pages = [normalize_text(page) for page in extracted.pages]
            extraction_quality = _grade_extraction(normalized_pages)
            if extraction_quality == ExtractionQuality.EMPTY:
                document = Document(
                    source_key=parsed.source_key,
                    title=parsed.source_key,
                    source_category=SourceCategory.OTHER_OFFICIAL.value,
                    language=parsed.language,
                    file_path=str(parsed.file_path),
                    file_name=parsed.file_name,
                    checksum=checksum,
                    document_date=parsed.document_date,
                    status=DocumentStatus.ACTIVE.value,
                    ingest_status=IngestStatus.FAILED.value,
                    extraction_quality=extraction_quality.value,
                    metadata_json={},
                )
                db.add(document)
                db.commit()
                run.files_failed += 1
                results.append(
                    IngestDocumentResult(
                        file_name=parsed.file_name,
                        classification=version_kind.value,
                        source_category=document.source_category,
                        title=document.title,
                        ingest_status=document.ingest_status,
                    )
                )
                continue

            first_page_text = normalized_pages[0] if normalized_pages else ""
            heading_title = first_page_text.splitlines()[0] if first_page_text else None
            title = resolve_title(parsed.source_key, extracted.title, heading_title, titles_map)
            source_category = classify_source(parsed.source_key, first_page_text)

            document = Document(
                source_key=parsed.source_key,
                title=title,
                source_category=source_category.value,
                language=parsed.language,
                file_path=str(parsed.file_path),
                file_name=parsed.file_name,
                checksum=checksum,
                document_date=parsed.document_date,
                status=DocumentStatus.ACTIVE.value,
                ingest_status=IngestStatus.PENDING.value,
                extraction_quality=extraction_quality.value,
                metadata_json={},
            )
            db.add(document)
            db.flush()

            text_chunks = [chunk for chunk in build_chunks(normalized_pages, parsed.language) if chunk.text.strip()]
            embedded_chunks = (
                await embedding_service.embed_texts_best_effort([chunk.text for chunk in text_chunks]) if text_chunks else []
            )
            if text_chunks and not embedded_chunks:
                raise RuntimeError("Could not generate embeddings for any chunk in the document.")

            skipped_chunk_count = max(0, len(text_chunks) - len(embedded_chunks))
            if skipped_chunk_count:
                LOGGER.warning("Skipped %s chunks for %s due to embedding failures", skipped_chunk_count, parsed.file_name)

            for chunk_index, embedding in embedded_chunks:
                chunk = text_chunks[chunk_index]
                db.add(
                    Chunk(
                        document_id=document.id,
                        chunk_index=chunk.chunk_index,
                        text=chunk.text,
                        page_number=chunk.page_number,
                        article_reference=chunk.article_reference,
                        section_reference=chunk.section_reference,
                        language=parsed.language,
                        token_estimate=chunk.token_estimate,
                        embedding=embedding,
                    )
                )
            document.metadata_json = {"skipped_chunk_count": skipped_chunk_count, "chunk_count": len(text_chunks)}

            _supersede_prior_documents(db, document, version_kind, previous_document)
            db.add(
                DocumentVersion(
                    source_key=document.source_key,
                    document_id=document.id,
                    previous_document_id=previous_document.id if previous_document else None,
                    version_kind=version_kind.value,
                )
            )
            document.ingest_status = IngestStatus.INDEXED.value
            run.files_indexed += 1
            results.append(
                IngestDocumentResult(
                    file_name=parsed.file_name,
                    classification=version_kind.value,
                    source_category=document.source_category,
                    title=document.title,
                    ingest_status=document.ingest_status,
                )
            )
            db.commit()
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("Failed to ingest %s", pdf_path)
            run.files_failed += 1
            db.commit()
            results.append(
                IngestDocumentResult(
                    file_name=pdf_path.name,
                    classification="failed",
                    source_category=SourceCategory.OTHER_OFFICIAL.value,
                    title=pdf_path.stem,
                    ingest_status=f"failed: {exc}",
                )
            )

    run.finished_at = datetime.now(UTC)
    run.status = "completed"
    run.summary_json = {"documents": [item.model_dump() for item in results]}
    db.add(run)
    db.commit()
    db.refresh(run)

    return IngestRunResponse(
        ingest_run_id=str(run.id),
        status=run.status,
        files_seen=run.files_seen,
        files_indexed=run.files_indexed,
        files_skipped=run.files_skipped,
        files_failed=run.files_failed,
        documents=results,
    )
