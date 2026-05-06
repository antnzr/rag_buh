from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Literal, TypedDict


class Environment(str, Enum):
    DEV = "dev"
    TEST = "test"
    PROD = "prod"


class DocumentStatus(str, Enum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    INACTIVE = "inactive"


class IngestStatus(str, Enum):
    PENDING = "pending"
    INDEXED = "indexed"
    FAILED = "failed"
    SKIPPED_DUPLICATE = "skipped_duplicate"


class ExtractionQuality(str, Enum):
    GOOD = "good"
    PARTIAL = "partial"
    POOR = "poor"
    EMPTY = "empty"


class VersionKind(str, Enum):
    NEW_DOCUMENT = "new_document"
    NEW_VERSION = "new_version"
    REPLACEMENT = "replacement"


class RetrievalSource(str, Enum):
    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"


class SourceCategory(str, Enum):
    TAX_CODE = "tax_code"
    FINANCE_GUIDANCE = "finance_guidance"
    LABOR_CODE = "labor_code"
    TAX_GUIDANCE = "tax_guidance"
    ACCOUNTING_GUIDANCE = "accounting_guidance"
    OTHER_OFFICIAL = "other_official"


LanguagePreference = Literal["ru", "kk", "en"]


class ClassificationResult(TypedDict):
    classification: VersionKind
    previous_document_id: str | None


@dataclass(frozen=True, slots=True)
class ParsedFilename:
    source_key: str
    document_date: date | None
    language: str
    file_name: str
    file_path: Path


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    title: str | None
    pages: list[str]


@dataclass(frozen=True, slots=True)
class ChunkInput:
    chunk_index: int
    text: str
    page_number: int | None
    article_reference: str | None
    section_reference: str | None
    token_estimate: int


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    text: str
    title: str
    file_name: str
    page_number: int | None
    article_reference: str | None
    document_date: date | None
    source_key: str
    source_category: SourceCategory
    score: float
    retrieval_source: RetrievalSource
