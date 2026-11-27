from __future__ import annotations

import ipaddress
import logging
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents import IngestionAgent, ObligationExtractionAgent
from ..agents.inputs import ClausePayload, IngestionInput, ObligationExtractionInput
from ..core.config import settings
from ..core.exceptions import ConflictError, ForbiddenError, NotFoundError, ProcessingError
from ..document_processing import document_metadata
from ..models import Obligation, RegulationDocument, RegulatoryClause, User
from ..models.enums import ProcessingStatus
from ..repositories import RegulationRepository
from ..schemas.regulation import UploadMetadata, UrlIngestRequest
from .audit_service import AuditService
from .citation_service import CitationService
from .configuration_service import ConfigurationService
from .storage_service import StorageService

logger = logging.getLogger(__name__)


class RegulationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = RegulationRepository(db)
        self.audit = AuditService(db)
        self.config = ConfigurationService(db)
        self.storage = StorageService(max_mb=self.config.value("sources.max_upload_mb"))
        self.citations = CitationService(db)
        self.provider = self.config.llm_provider()

    def list(
        self,
        filters: dict | None,
        page: int,
        page_size: int,
        sort_by: str | None,
        sort_order: str,
        search: str | None,
    ) -> tuple[list[dict], int]:
        return self.repository.list_enriched(
            filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
            search=search,
        )

    def get(self, document_id: int) -> RegulationDocument:
        document = self.repository.get_with_clauses(document_id)
        if document is None:
            raise NotFoundError(f"Regulatory document {document_id} was not found")
        return document

    def clauses(self, document_id: int) -> list:
        self.get(document_id)
        return self.repository.list_clauses(document_id)

    def upload(
        self,
        *,
        content: bytes,
        filename: str,
        content_type: str | None,
        metadata: UploadMetadata,
        user: User,
    ) -> RegulationDocument:
        path, document_hash = self.storage.save(content, filename, content_type)
        if self.repository.get_by_hash(document_hash):
            raise ConflictError("This document has already been uploaded (identical SHA-256 hash)")
        title = metadata.document_title or filename.rsplit(".", 1)[0]
        document = self.repository.create(
            RegulationDocument(
                regulator=metadata.regulator,
                document_title=title,
                circular_number=metadata.circular_number,
                document_type=metadata.document_type,
                publication_date=metadata.publication_date,
                effective_date=metadata.effective_date,
                source_url=metadata.source_url,
                file_path=path,
                document_hash=document_hash,
                processing_status=ProcessingStatus.UPLOADED,
            )
        )
        self.audit.log(
            user_id=user.id,
            entity_type="RegulationDocument",
            entity_id=document.id,
            action="DOCUMENT_UPLOADED",
            new={"file_name": filename, "regulator": document.regulator, "hash": document_hash[:12]},
        )
        self.db.commit()
        return self.process_document(document.id, user)

    def create_from_url(self, payload: UrlIngestRequest, user: User) -> RegulationDocument:
        if not self.config.value("sources.monitoring_enabled", False):
            raise ForbiddenError("Regulatory source monitoring is disabled by configuration")
        url = str(payload.url)
        parsed = urlparse(url)
        http_allowed = self.config.value("sources.allow_http_urls", False) and settings.app_env == "development"
        if parsed.scheme != "https" and not http_allowed:
            raise ForbiddenError("Only HTTPS document URLs are allowed")
        try:
            address = ipaddress.ip_address(parsed.hostname or "")
            if not address.is_global:
                raise ForbiddenError("Private or local network URLs are not permitted")
        except ValueError:
            pass  # ordinary hostname
        try:
            response = httpx.get(url, timeout=20.0, follow_redirects=True)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProcessingError(f"Unable to fetch document URL: {exc}") from exc
        filename = parsed.path.rsplit("/", 1)[-1] or "document.pdf"
        path, document_hash = self.storage.save(
            content=response.content,
            filename=filename,
            content_type=response.headers.get("content-type"),
        )
        if self.repository.get_by_hash(document_hash):
            raise ConflictError("This document has already been uploaded")
        document = self.repository.create(
            RegulationDocument(
                regulator=payload.regulator,
                document_title=payload.document_title or filename or "Regulatory document",
                circular_number=payload.circular_number,
                document_type=payload.document_type,
                source_url=url,
                file_path=path,
                document_hash=document_hash,
                processing_status=ProcessingStatus.UPLOADED,
            )
        )
        self.audit.log(
            user_id=user.id,
            entity_type="RegulationDocument",
            entity_id=document.id,
            action="DOCUMENT_URL_INGESTED",
            new={"source_url": url},
        )
        self.db.commit()
        return self.process_document(document.id, user)

    def process_document(self, document_id: int, user: User, *, force: bool = False) -> RegulationDocument:
        document = self.get(document_id)
        if document.processing_status == ProcessingStatus.COMPLETED and document.clauses and not force:
            return document
        document.processing_status = ProcessingStatus.PROCESSING
        document.extraction_error = None
        self.db.flush()
        try:
            ingestion = IngestionAgent(self.provider).run(
                IngestionInput(
                    file_path=document.file_path or "",
                    filename=document.file_path.rsplit("/", 1)[-1] if document.file_path else "document.pdf",
                    content_type="application/octet-stream",
                    regulator=document.regulator,
                    document_title=document.document_title,
                    circular_number=document.circular_number,
                    document_type=document.document_type,
                    source_url=document.source_url,
                ),
                ocr_enabled=bool(self.config.value("documents.ocr_enabled", True)),
                ocr_dpi=int(self.config.value("documents.ocr_dpi", 200)),
                max_context_chars=int(self.config.value("ai.max_context_chars", 12000)),
                fallback_chunk_size=int(self.config.value("documents.chunk_size", 1200)),
                apply_cleaning=bool(self.config.value("documents.clean_text", True)),
            )
            metadata = document_metadata.extract_metadata(
                ingestion.text[: int(self.config.value("ai.max_context_chars", 12000))],
                self.provider,
                regulator=document.regulator,
                document_type=document.document_type,
                fallback_title=document.document_title,
                circular_number=document.circular_number,
            )
            if not document.document_title or document.document_title.startswith("document"):
                document.document_title = metadata.document_title
            if metadata.circular_number and not document.circular_number:
                document.circular_number = metadata.circular_number
            if metadata.publication_date and not document.publication_date:
                document.publication_date = metadata.publication_date
            if metadata.effective_date and not document.effective_date:
                document.effective_date = metadata.effective_date

            document.clauses.clear()
            self.db.flush()
            for clause in ingestion.clauses.clauses:
                document.clauses.append(
                    RegulatoryClause(
                        clause_number=clause.clause_number[:80],
                        page_number=clause.page_number,
                        clause_text=clause.clause_text,
                        source_start_offset=clause.source_start_offset,
                        source_end_offset=clause.source_end_offset,
                    )
                )
            threshold = float(self.config.value("sources.ingestion_confidence_threshold", 0.65))
            document.processing_status = (
                ProcessingStatus.NEEDS_REVIEW if ingestion.confidence < threshold else ProcessingStatus.COMPLETED
            )
            self.audit.log(
                user_id=user.id,
                entity_type="RegulationDocument",
                entity_id=document.id,
                action="DOCUMENT_PROCESSED",
                new={
                    "clauses": len(document.clauses),
                    "ocr_used": ingestion.ocr_used,
                    "status": document.processing_status.value,
                },
            )
        except Exception as exc:
            logger.exception("Document processing failed for %s", document_id)
            document.processing_status = ProcessingStatus.FAILED
            document.extraction_error = f"{type(exc).__name__}: {exc}"
            self.audit.log(
                user_id=user.id,
                entity_type="RegulationDocument",
                entity_id=document.id,
                action="DOCUMENT_PROCESSING_FAILED",
                new={"error": document.extraction_error},
            )
        self.db.commit()
        return self.get(document_id)

    def extract_obligations(self, document_id: int, user: User, *, force: bool = False) -> list[Obligation]:
        document = self.get(document_id)
        if document.processing_status == ProcessingStatus.FAILED:
            raise ProcessingError("Cannot extract obligations from a failed document")
        existing = list(
            self.db.scalars(
                select(Obligation)
                .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
                .where(RegulatoryClause.document_id == document_id)
            ).all()
        )
        if existing and not force:
            return existing
        clauses = self.repository.list_clauses(document_id)
        if not clauses:
            raise ProcessingError("Document has no clauses; run ingestion first")
        result = ObligationExtractionAgent(self.provider).run(
            ObligationExtractionInput(
                document_id=document_id,
                regulator=document.regulator,
                document_title=document.document_title,
                clauses=[
                    ClausePayload(
                        id=clause.id,
                        clause_number=clause.clause_number,
                        clause_text=clause.clause_text,
                        page_number=clause.page_number,
                    )
                    for clause in clauses
                ],
            )
        )
        created: list[Obligation] = []
        for item in result.value.obligations:
            obligation = Obligation(
                clause_id=item.clause_id,
                obligation_text=item.obligation_text,
                obligation_type=item.obligation_type,
                responsible_role=item.responsible_role,
                explicit_deadline=item.explicit_deadline,
                deadline_basis=item.deadline_basis,
                applicability_conditions=item.applicability_conditions,
                required_evidence=item.required_evidence,
                confidence_score=item.confidence_score,
                explanation=item.explanation,
                needs_officer_review=item.needs_officer_review,
            )
            self.db.add(obligation)
            self.db.flush()
            self.citations.verify_obligation(obligation)
            created.append(obligation)
        self.audit.log(
            user_id=user.id,
            entity_type="RegulationDocument",
            entity_id=document_id,
            action="OBLIGATIONS_EXTRACTED",
            new={"count": len(created), "provider": self.provider.name},
        )
        self.db.commit()
        return created

    def analyze(self, document_id: int, user: User):
        from .workflow_service import WorkflowService

        return WorkflowService(self.db).run_analysis(document_id, user)
