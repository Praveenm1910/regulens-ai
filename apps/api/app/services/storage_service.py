from __future__ import annotations

import hashlib
import uuid
from datetime import datetime
from pathlib import Path

from ..core.config import settings
from ..core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
ALLOWED_MIME = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "text/markdown",
    "application/octet-stream",
}


class StorageService:
    """Validates and stores untrusted uploads with hashed, safe filenames."""

    def __init__(self, max_mb: float | None = None) -> None:
        self.max_mb = float(max_mb) if max_mb is not None else float(settings.max_upload_size_mb)

    def validate(self, filename: str, content_type: str | None, size: int) -> str:
        suffix = Path(filename or "").suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise ValidationError("Only PDF, DOCX, TXT and MD files are supported")
        if content_type and content_type not in ALLOWED_MIME:
            raise ValidationError(f"Unsupported MIME type: {content_type}")
        limit = self.max_mb * 1024 * 1024
        if size <= 0:
            raise ValidationError("Uploaded file is empty")
        if size > limit:
            raise ValidationError(f"File exceeds the {self.max_mb:g} MB limit")
        return suffix

    def save(self, content: bytes, filename: str, content_type: str | None) -> tuple[str, str]:
        suffix = self.validate(filename, content_type, len(content))
        document_hash = hashlib.sha256(content).hexdigest()
        directory = settings.upload_path / datetime.utcnow().strftime("%Y%m")
        directory.mkdir(parents=True, exist_ok=True)
        safe_name = f"{uuid.uuid4().hex}{suffix}"
        path = directory / safe_name
        path.write_bytes(content)
        return str(path), document_hash
