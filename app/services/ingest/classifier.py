from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from app.core.types import SourceCategory

LOGGER = logging.getLogger(__name__)

SOURCE_CATEGORY_MAP: dict[str, SourceCategory] = {
    "tax_codex": SourceCategory.TAX_CODE,
    "buh_finance": SourceCategory.FINANCE_GUIDANCE,
    "trudovoy_kodex": SourceCategory.LABOR_CODE,
}


def load_titles_map(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_title(source_key: str, metadata_title: str | None, heading_title: str | None, titles_map: dict[str, str]) -> str:
    for candidate in (metadata_title, heading_title, titles_map.get(source_key)):
        if candidate:
            normalized = candidate.strip()
            if normalized:
                return normalized
    return source_key


def classify_source(source_key: str, first_page_text: str) -> SourceCategory:
    if source_key in SOURCE_CATEGORY_MAP:
        return SOURCE_CATEGORY_MAP[source_key]

    normalized = f"{source_key}\n{first_page_text}".lower()
    heuristics: list[tuple[str, SourceCategory]] = [
        (r"налогов|ндс|корпоративн", SourceCategory.TAX_GUIDANCE),
        (r"трудов|заработн|работник", SourceCategory.LABOR_CODE),
        (r"бухгалтер|финанс|учет", SourceCategory.ACCOUNTING_GUIDANCE),
    ]
    for pattern, category in heuristics:
        if re.search(pattern, normalized):
            return category

    LOGGER.warning("Could not confidently classify source_key=%s; using other_official", source_key)
    return SourceCategory.OTHER_OFFICIAL
