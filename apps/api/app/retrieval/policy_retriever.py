from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Control, Policy
from .embedding_service import EmbeddingService


class PolicyRetriever:
    """Approved-source-only retrieval for mapping and grounded Q&A."""

    def __init__(self, db: Session, embedding_service: EmbeddingService | None = None) -> None:
        self.db = db
        self.embeddings = embedding_service or EmbeddingService(db)

    def retrieve(self, query: str, top_k: int = 5) -> tuple[list[dict], list[dict]]:
        policies = list(self.db.query(Policy).filter(Policy.approval_status == "APPROVED").all())
        controls = list(self.db.query(Control).all())
        for policy in policies:
            self.embeddings.store("policy", policy.id, f"{policy.policy_name}\n{policy.policy_content}")
        for control in controls:
            self.embeddings.store("control", control.id, f"{control.control_code} {control.control_name}\n{control.description}")

        policy_hits = {entity_id: score for entity_id, score in self.embeddings.search("policy", query, top_k)}
        control_hits = {entity_id: score for entity_id, score in self.embeddings.search("control", query, top_k)}
        policy_map = {policy.id: policy for policy in policies}
        control_map = {control.id: control for control in controls}
        return (
            [
                {
                    "id": policy.id,
                    "policy_name": policy.policy_name,
                    "content": policy.policy_content,
                    "department": policy.department,
                    "relevance_score": round(score, 3),
                }
                for entity_id, score in policy_hits.items()
                if (policy := policy_map.get(entity_id)) is not None
            ],
            [
                {
                    "id": control.id,
                    "control_code": control.control_code,
                    "control_name": control.control_name,
                    "description": control.description,
                    "implementation_status": control.implementation_status.value
                    if hasattr(control.implementation_status, "value")
                    else str(control.implementation_status),
                    "evidence_reference": control.evidence_reference,
                    "relevance_score": round(score, 3),
                }
                for entity_id, score in control_hits.items()
                if (control := control_map.get(entity_id)) is not None
            ],
        )
