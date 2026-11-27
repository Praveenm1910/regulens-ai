from __future__ import annotations

from pathlib import Path

from ..core.exceptions import ProcessingError
from .text_cleaner import clean_text


def is_ocr_available() -> bool:
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def ocr_pdf(path: str | Path, dpi: int = 200) -> tuple[list[str], str]:
    """Run OCR on every page of a scanned PDF.

    Failures are raised explicitly so the document is marked FAILED instead of
    being reported as successfully processed without text.
    """
    if not is_ocr_available():
        raise ProcessingError("Tesseract OCR is not available; install the tesseract binary to process scanned PDFs")
    try:
        from io import BytesIO

        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise ProcessingError("OCR dependencies are missing") from exc

    pages: list[str] = []
    try:
        with fitz.open(path) as document:
            for page in document:
                pixmap = page.get_pixmap(dpi=dpi)
                image = Image.open(BytesIO(pixmap.tobytes("png")))
                pages.append(clean_text(pytesseract.image_to_string(image)))
    except Exception as exc:
        raise ProcessingError(f"OCR failed: {exc}") from exc
    return pages, "\n\n".join(pages)


def ocr_image(path: str | Path) -> str:
    if not is_ocr_available():
        raise ProcessingError("Tesseract OCR is not available")
    try:
        import pytesseract
        from PIL import Image

        with Image.open(path) as image:
            return clean_text(pytesseract.image_to_string(image))
    except Exception as exc:
        raise ProcessingError(f"OCR failed: {exc}") from exc
