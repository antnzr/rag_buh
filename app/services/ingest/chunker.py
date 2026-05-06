from __future__ import annotations

import re
from collections.abc import Iterable

from app.core.types import ChunkInput

ARTICLE_RE = re.compile(r"(Статья\s+\d+[^\n]*)", re.IGNORECASE)
SECTION_RE = re.compile(r"(Раздел\s+[A-ZА-Я0-9IVX]+[^\n]*)", re.IGNORECASE)


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))


def _split_by_article(text: str) -> list[tuple[str, str | None]]:
    matches = list(ARTICLE_RE.finditer(text))
    if not matches:
        return []
    chunks: list[tuple[str, str | None]] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        chunks.append((text[start:end].strip(), match.group(1).strip()))
    return [chunk for chunk in chunks if chunk[0]]


def _split_by_word_count(text: str, min_words: int = 600, max_words: int = 900, overlap: int = 100) -> list[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text.strip()]

    chunks: list[str] = []
    step = max_words - overlap
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        current = words[start:end]
        if len(current) < min_words and chunks:
            chunks[-1] = f"{chunks[-1]} {' '.join(current)}".strip()
            break
        chunks.append(" ".join(current).strip())
        start += step
    return [chunk for chunk in chunks if chunk]


def build_chunks(pages: Iterable[str], language: str) -> list[ChunkInput]:
    result: list[ChunkInput] = []
    chunk_index = 0
    for page_number, page_text in enumerate(pages, start=1):
        normalized = page_text.strip()
        if not normalized:
            continue
        article_chunks = _split_by_article(normalized)
        if article_chunks:
            for chunk_text, article_reference in article_chunks:
                result.append(
                    ChunkInput(
                        chunk_index=chunk_index,
                        text=chunk_text,
                        page_number=page_number,
                        article_reference=article_reference,
                        section_reference=_extract_section(chunk_text),
                        token_estimate=estimate_tokens(chunk_text),
                    )
                )
                chunk_index += 1
            continue
        for chunk_text in _split_by_word_count(normalized):
            result.append(
                ChunkInput(
                    chunk_index=chunk_index,
                    text=chunk_text,
                    page_number=page_number,
                    article_reference=None,
                    section_reference=_extract_section(chunk_text),
                    token_estimate=estimate_tokens(chunk_text),
                )
            )
            chunk_index += 1
    return result


def _extract_section(text: str) -> str | None:
    match = SECTION_RE.search(text)
    return match.group(1).strip() if match else None
