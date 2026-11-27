from __future__ import annotations

from sqlalchemy.orm import Session

from ..agents import ComplianceQAAgent
from ..agents.inputs import QAInput
from ..core.exceptions import ForbiddenError
from ..core.config import settings
from ..retrieval import EmbeddingService, PolicyRetriever
from .audit_service import AuditService


class QAService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.retriever = PolicyRetriever(db, EmbeddingService(db))
        self.audit = AuditService(db)

    def ask(self, question: str, user) -> dict:
        if not settings.enable_policy_qa:
            raise ForbiddenError("Policy Q&A is disabled by configuration")
        policies, controls = self.retriever.retrieve(question, top_k=5)
        sources = [
            {
                "id": f"POL-{policy['id']}",
                "title": policy["policy_name"],
                "text": policy["content"],
                "kind": "POLICY",
            }
            for policy in policies
        ] + [
            {
                "id": f"CTRL-{control['id']}",
                "title": f"{control['control_code']} {control['control_name']}",
                "text": control["description"],
                "kind": "CONTROL",
            }
            for control in controls
        ]
        answer = ComplianceQAAgent().run(QAInput(question=question, sources=sources)).value
        self.audit.log(
            user_id=user.id,
            entity_type="PolicyQA",
            entity_id="question",
            action="POLICY_QA_ASKED",
            new={"question": question[:200], "citations": answer.citations},
        )
        self.db.commit()
        return answer.model_dump()
