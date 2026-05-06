from __future__ import annotations

from pathlib import Path


def scan_pdf_files(source_dir: Path) -> list[Path]:
    return sorted(path for path in source_dir.glob("*.pdf") if path.is_file())
