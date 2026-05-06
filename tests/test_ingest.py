from __future__ import annotations

from pathlib import Path

from app.services.ingest.chunker import build_chunks
from app.utils.checksums import sha256_for_file
from app.utils.filenames import parse_source_filename


def test_parse_source_filename() -> None:
    parsed = parse_source_filename(Path("tax_codex_18-07-2025.rus.pdf"))
    assert parsed.source_key == "tax_codex"
    assert parsed.language == "rus"
    assert parsed.document_date is not None
    assert parsed.document_date.year == 2025


def test_sha256_for_file(tmp_path: Path) -> None:
    target = tmp_path / "demo.txt"
    target.write_text("abc", encoding="utf-8")
    assert sha256_for_file(target) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_article_aware_chunking() -> None:
    pages = [
        "Статья 1 Общие положения\nТекст статьи.\nСтатья 2 Налоги\nЕще текст статьи.",
    ]
    chunks = build_chunks(pages, "rus")
    assert len(chunks) == 2
    assert chunks[0].article_reference is not None
