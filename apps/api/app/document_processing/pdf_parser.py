from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..core.exceptions import ProcessingError
from .text_cleaner import clean_text


@dataclass
class ParsedDocument:
    pages: list[str] = field(default_factory=list)
    full_text: str = ""
    page_count: int = 0
    is_scanned: bool = False

    @property
    def average_chars_per_page(self) -> float:
        return (sum(len(page) for page in self.pages) / self.page_count) if self.page_count else 0.0


def extract_pdf(path: str | Path, *, ocr_threshold: int = 60) -> ParsedDocument:
    """Extract text and page offsets using PyMuPDF.

    OCR is not silently performed here: a scanned document is flagged so that
    the ingestion agent can explicitly invoke the OCR processor.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:  # pragma: no cover - dependency is required
        raise ProcessingError("PyMuPDF is not installed") from exc

    file_path = Path(path)
    if not file_path.is_file():
        raise ProcessingError(f"PDF file not found: {file_path.name}")
    try:
        with fitz.open(file_path) as document:
            pages = [clean_text(page.get_text("text")) for page in document]
            page_count = len(pages)
    except Exception as exc:
        raise ProcessingError(f"Unable to parse PDF: {exc}") from exc
    if page_count == 0:
        raise ProcessingError("PDF contains no pages")
    full_text = "\n\n".join(pages)
    return ParsedDocument(
        pages=pages,
        full_text=full_text,
        page_count=page_count,
        is_scanned=(sum(len(page) for page in pages) / page_count) < ocr_threshold,
    )
