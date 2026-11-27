from __future__ import annotations

from pathlib import Path

from ..core.exceptions import ProcessingError
from .text_cleaner import clean_text


def extract_docx(path: str | Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover
        raise ProcessingError("python-docx is not installed") from exc
    try:
        document = Document(str(path))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return clean_text("\n".join(parts))
    except Exception as exc:
        raise ProcessingError(f"Unable to parse DOCX: {exc}") from exc
