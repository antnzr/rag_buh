from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from app.core.types import ParsedFilename

FILENAME_RE = re.compile(r"^(?P<source>[a-z0-9_]+)_(?P<date>\d{2}-\d{2}-\d{4})\.(?P<lang>[a-z]{3})\.pdf$")


def parse_source_filename(path: Path) -> ParsedFilename:
    match = FILENAME_RE.match(path.name)
    if match is None:
        raise ValueError(f"Unsupported file name format: {path.name}")

    date_value = datetime.strptime(match.group("date"), "%d-%m-%Y").date()
    return ParsedFilename(
        source_key=match.group("source"),
        document_date=date_value,
        language=match.group("lang"),
        file_name=path.name,
        file_path=path,
    )
