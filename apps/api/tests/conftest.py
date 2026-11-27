from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "regulens-test-secret-key-1234567890")
os.environ.setdefault("LLM_PROVIDER", "mock")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.permissions import UserRole
from app.core.security import hash_password
from app.database.base import Base
from app.main import app
from app.models import (
    ActionItem,
    Finding,
    Obligation,
    RegulationDocument,
    RegulatoryClause,
    User,
)
from app.models.enums import (
    ActionStatus,
    CitationStatus,
    MappingStatus,
    ProcessingStatus,
    ReviewStatus,
    Severity,
)


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    from app import models  # noqa: F401 - register all mappers before create_all

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db(engine) -> Session:
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def users(db: Session) -> dict[str, User]:
    records: dict[str, User] = {}
    for key, name, email, role in (
        ("officer", "Aarav Mehta", "officer@regulens.demo", UserRole.COMPLIANCE_OFFICER),
        ("owner", "Priya Nair", "owner@regulens.demo", UserRole.CONTROL_OWNER),
        ("viewer", "Vikram Rao", "viewer@regulens.demo", UserRole.VIEWER),
        ("admin", "Admin User", "admin@regulens.demo", UserRole.ADMIN),
    ):
        user = User(
            name=name,
            email=email,
            password_hash=hash_password("DemoPass123!"),
            role=role,
            department="Test",
            is_active=True,
        )
        db.add(user)
        db.flush()
        records[key] = user
    db.commit()
    return records


@pytest.fixture
def sample_document(db: Session) -> RegulationDocument:
    document = RegulationDocument(
        regulator="RBI",
        document_title="RBI SYNTHETIC Cyber Resilience",
        circular_number="SYN-RBI-TEST-001",
        document_type="CIRCULAR",
        document_hash="test-document-hash-001",
        processing_status=ProcessingStatus.COMPLETED,
    )
    db.add(document)
    db.flush()

    clause_text = "The regulated entity shall maintain a board-approved cyber resilience policy and review it annually."
    clause = RegulatoryClause(
        document_id=document.id,
        clause_number="1.1",
        page_number=1,
        clause_text=clause_text,
        source_start_offset=0,
        source_end_offset=len(clause_text),
    )
    db.add(clause)
    db.flush()

    obligation = Obligation(
        clause_id=clause.id,
        obligation_text=clause_text,
        obligation_type="RISK_MANAGEMENT",
        responsible_role="Compliance Officer",
        confidence_score=0.91,
        needs_officer_review=False,
    )
    db.add(obligation)
    db.commit()
    return document


@pytest.fixture
def sample_finding(db: Session, sample_document: RegulationDocument) -> Finding:
    obligation = db.query(Obligation).one()
    finding = Finding(
        obligation_id=obligation.id,
        gap_description="No approved internal policy fully covers the annual review requirement.",
        gap_type="MISSING_POLICY",
        mapping_status=MappingStatus.NOT_COVERED,
        severity=Severity.HIGH,
        confidence_score=0.88,
        rationale="The stored policy extract does not mention the annual board review.",
        review_status=ReviewStatus.PENDING,
        citation_status=CitationStatus.VERIFIED,
    )
    db.add(finding)
    db.flush()
    action = ActionItem(
        finding_id=finding.id,
        title="Update cyber resilience policy",
        task_description="Add an explicit annual board review step and retain approval evidence.",
        priority=Severity.HIGH,
        status=ActionStatus.PENDING_APPROVAL,
        required_evidence=["Updated policy", "Board approval minute"],
    )
    db.add(action)
    db.commit()
    return finding


@pytest.fixture
def token(client: TestClient, users: dict[str, User]):
    def _token(role: str = "officer") -> dict[str, str]:
        email = users[role].email
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "DemoPass123!"},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _token
