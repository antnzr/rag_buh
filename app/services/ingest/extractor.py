from __future__ import annotations

from pathlib import Path

import fitz

from app.core.types import ExtractedDocument


def extract_pdf(path: Path) -> ExtractedDocument:
    document = fitz.open(path)
    try:
        metadata_title = document.metadata.get("title") if document.metadata else None
        pages = [page.get_text("text") for page in document]
        return ExtractedDocument(title=metadata_title, pages=pages)
    finally:
        document.close()
