from __future__ import annotations

from pathlib import Path

from ai_contracts import ClauseExtractionResult
from pydantic import BaseModel

from ..core.exceptions import ProcessingError
from ..document_processing import clean_text, extract_docx, extract_pdf, ocr_pdf
from .base_agent import BaseAgent
from .inputs import IngestionInput


class IngestionResult(BaseModel):
    text: str
    pages: list[str]
    page_count: int
    is_scanned: bool
    ocr_used: bool
    confidence: float
    clauses: ClauseExtractionResult


class IngestionAgent(BaseAgent):
    agent_name = "document_ingestion"
    task = "document_metadata"
    output_model = IngestionResult
    MAX_METADATA_CHARS = 12000

    def run(self, payload: IngestionInput) -> IngestionResult:
        suffix = payload.filename.lower().rsplit(".", 1)[-1]
        if suffix == "pdf":
            parsed = extract_pdf(payload.file_path)
            ocr_used = False
            if parsed.is_scanned:
                pages, text = ocr_pdf(payload.file_path)
                parsed.pages = pages
                parsed.full_text = text
                ocr_used = True
        elif suffix in {"docx", "txt", "md"}:
            text = (
                extract_docx(payload.file_path)
                if suffix == "docx"
                else clean_text(Path(payload.file_path).read_text(encoding="utf-8", errors="replace"))
            )
            parsed = type("Parsed", (), {"pages": [text], "full_text": text, "page_count": 1, "is_scanned": False})()
            ocr_used = False
        else:
            raise ProcessingError(f"Unsupported file type: {suffix}")

        if not parsed.full_text.strip():
            raise ProcessingError("No text could be extracted from the uploaded document")

        from .clause_extraction_agent import ClauseExtractionAgent

        clause_result = ClauseExtractionAgent(self.provider).run_text(parsed.full_text, parsed.pages)
        return IngestionResult(
            text=parsed.full_text[:self.MAX_METADATA_CHARS * 4],
            pages=parsed.pages,
            page_count=parsed.page_count,
            is_scanned=parsed.is_scanned,
            ocr_used=ocr_used,
            confidence=clause_result.confidence,
            clauses=clause_result.value,
        )
