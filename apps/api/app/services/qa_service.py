from __future__ import annotations

from sqlalchemy.orm import Session

from ..agents import ComplianceQAAgent
from ..agents.inputs import QAInput
from ..core.exceptions import ForbiddenError
from ..retrieval import EmbeddingService, PolicyRetriever
from .audit_service import AuditService
from .configuration_service import ConfigurationService


class QAService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.retriever = PolicyRetriever(db, EmbeddingService(db))
        self.audit = AuditService(db)
        self.config = ConfigurationService(db)

    def ask(self, question: str, user) -> dict:
        if not self.config.value("ai.agents_enabled", True):
            raise ForbiddenError("Policy Q&A is disabled by configuration")
        top_k = int(self.config.value("integrations.retrieval_top_k", 5))
        policies, controls = self.retriever.retrieve(question, top_k=top_k)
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
        answer = ComplianceQAAgent(self.config.llm_provider()).run(QAInput(question=question, sources=sources)).value
        disclaimer = str(self.config.value("rules.disclaimer", "") or "")
        if disclaimer and hasattr(answer, "disclaimer"):
            answer.disclaimer = f"{answer.disclaimer} {disclaimer}".strip()
        self.audit.log(
            user_id=user.id,
            entity_type="PolicyQA",
            entity_id="question",
            action="POLICY_QA_ASKED",
            new={"question": question[:200], "citations": answer.citations},
        )
        self.db.commit()
        return answer.model_dump()
