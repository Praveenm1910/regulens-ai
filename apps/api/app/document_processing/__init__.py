"""Document ingestion and text processing components."""

from .clause_splitter import ClauseSpan, split_clauses
from .docx_parser import extract_docx
from .ocr_processor import is_ocr_available, ocr_pdf
from .pdf_parser import ParsedDocument, extract_pdf
from .text_cleaner import clean_text

__all__ = [
    "ClauseSpan",
    "ParsedDocument",
    "clean_text",
    "extract_docx",
    "extract_pdf",
    "is_ocr_available",
    "ocr_pdf",
    "split_clauses",
]
