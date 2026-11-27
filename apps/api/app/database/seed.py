from __future__ import annotations

import csv
import hashlib
import logging
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import PROJECT_ROOT
from ..document_processing import extract_pdf
from ..models import ActionItem, Finding, RegulationDocument, User
from ..models.enums import ProcessingStatus
from ..repositories import UserRepository
from ..schemas.control import ControlImportRow
from ..services import (
    AuthService,
    ControlService,
    PolicyService,
    RegulationService,
    WorkflowService,
)
from .session import SessionLocal, init_db

logger = logging.getLogger(__name__)
DATA = PROJECT_ROOT / "data"


def _header_value(text: str, key: str) -> str | None:
    match = re.search(rf"(?im)^{key}:\s*(.+)$", text)
    return match.group(1).strip() if match else None


def _parse_ddmmyyyy(value: str | None):
    from datetime import datetime

    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date()
    except ValueError:
        return None


def create_demo_pdf() -> Path:
    """Generate a synthetic PDF so PDF upload/extraction can be demonstrated."""
    target = DATA / "regulations" / "RBI_SYNTHETIC_Cyber_Resilience.pdf"
    if target.exists():
        return target
    try:
        import fitz
    except ImportError:  # pragma: no cover
        return DATA / "regulations" / "RBI_SYNTHETIC_Cyber_Resilience.txt"
    source = (DATA / "regulations" / "RBI_SYNTHETIC_Cyber_Resilience.txt").read_text(encoding="utf-8")
    document = fitz.open()
    page = document.new_page()
    page.insert_text((50, 60), "SYNTHETIC DEMO DATA - NOT AN OFFICIAL REGULATORY INTERPRETATION", fontsize=9)
    y = 90
    for line in source.splitlines():
        if y > 780:
            page = document.new_page()
            y = 60
        page.insert_text((50, y), line[:105], fontsize=8)
        y += 14
    document.save(target)
    document.close()
    parsed = extract_pdf(target)
    if not parsed.full_text.strip():
        raise RuntimeError("Generated demo PDF did not contain extractable text")
    return target


def seed_policies(db: Session, officer: User) -> int:
    service = PolicyService(db)
    content = (DATA / "policies" / "policy_handbook.md").read_text(encoding="utf-8")
    sections = re.split(r"(?m)^##\s+", content)[1:]
    count = 0
    for index, section in enumerate(sections, start=1):
        lines = section.strip().splitlines()
        name = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        if not body:
            continue
        service.create(
            policy_name=f"{name} (v{index}.0)" if "(" not in name else name,
            policy_content=body,
            policy_version="1.0",
            department="Compliance",
            approval_status="APPROVED",
            source_path=str(DATA / "policies" / "policy_handbook.md"),
            user=officer,
        )
        count += 1
    return count


def seed_controls(db: Session, officer: User) -> int:
    path = DATA / "controls" / "control_register.csv"
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = [ControlImportRow(**row) for row in csv.DictReader(handle)]
    created, _ = ControlService(db).import_controls(rows, officer)
    return created


def seed_regulations(db: Session, officer: User) -> int:
    service = RegulationService(db)
    count = 0
    for path in sorted((DATA / "regulations").glob("*.txt")):
        content = path.read_text(encoding="utf-8")
        document_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        existing = db.scalar(select(RegulationDocument).where(RegulationDocument.document_hash == document_hash))
        if existing is not None:
            # Idempotent seed: do not re-ingest healthy documents, but recover a
            # partially seeded/failed one instead of silently skipping it.
            if existing.processing_status != ProcessingStatus.FAILED:
                continue
            service.process_document(existing.id, officer, force=True)
            service.extract_obligations(existing.id, officer, force=True)
            count += 1
            continue
        title = path.stem.replace("_", " ")
        from ..models import RegulationDocument as Doc

        doc = service.repository.create(
            Doc(
                regulator=_header_value(content, "Regulator") or "UNSPECIFIED",
                document_title=title,
                circular_number=_header_value(content, "Circular number"),
                document_type=_header_value(content, "Document type") or "CIRCULAR",
                publication_date=_parse_ddmmyyyy(_header_value(content, "Publication date")),
                effective_date=_parse_ddmmyyyy(_header_value(content, "Effective date")),
                file_path=str(path),
                document_hash=document_hash,
            )
        )
        db.commit()
        service.process_document(doc.id, officer, force=True)
        service.extract_obligations(doc.id, officer, force=True)
        count += 1
    return count


def seed() -> dict:
    init_db()
    db = SessionLocal()
    try:
        AuthService(db).ensure_demo_users()
        officer = UserRepository(db).find_by_email("officer@regulens.demo")
        if officer is None:
            raise RuntimeError("Demo compliance officer account was not created")
        pdf_path = create_demo_pdf()
        documents = seed_regulations(db, officer)
        policies = seed_policies(db, officer)
        controls = seed_controls(db, officer)
        workflow_results = []
        for document in db.scalars(select(RegulationDocument).order_by(RegulationDocument.id)).all():
            already_analysed = any(
                obligation.findings
                for clause in document.clauses
                for obligation in clause.obligations
            )
            if already_analysed:
                continue
            workflow_results.append(WorkflowService(db).run_analysis(document.id, officer))
        findings_count = db.query(Finding).count()
        actions_count = db.query(ActionItem).count()
        return {
            "demo_pdf": str(pdf_path),
            "documents_seeded": documents,
            "policies_seeded": policies,
            "controls_seeded": controls,
            "workflow_runs": len(workflow_results),
            "findings_total": findings_count,
            "actions_total": actions_count,
        }
    finally:
        db.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    result = seed()
    for key, value in result.items():
        logger.info("seed %s: %s", key, value)


if __name__ == "__main__":
    main()
