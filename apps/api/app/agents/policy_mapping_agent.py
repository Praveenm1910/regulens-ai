from __future__ import annotations

from ai_contracts import MappingContract, MappingResult
from sqlalchemy.orm import Session

from ..integrations.llm.base_provider import LLMProvider
from ..retrieval import EmbeddingService, PolicyRetriever
from .base_agent import SAFETY_PREFIX, AgentResult, BaseAgent
from .inputs import MappingInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nCompare the obligation with the supplied approved policies and controls. "
    "Similar wording alone is not evidence of full coverage. Explain the match with retrieved text. "
    "Allowed mapping_status values: COVERED, PARTIALLY_COVERED, NOT_COVERED, NEEDS_REVIEW."
)


class PolicyMappingAgent(BaseAgent):
    agent_name = "policy_mapping"
    task = "policy_mapping"
    output_model = MappingResult
    system_prompt = SYSTEM_PROMPT

    def __init__(self, db: Session, provider: LLMProvider | None = None) -> None:
        super().__init__(provider)
        self.retriever = PolicyRetriever(db, EmbeddingService(db))

    def run(
        self, payload: MappingInput, *, min_confidence: float = 0.0, top_k: int = 5
    ) -> AgentResult[MappingResult]:
        accepted: list[MappingContract] = []
        confidences: list[float] = []
        for obligation in payload.obligations:
            policies, controls = self.retriever.retrieve(obligation.get("obligation_text", ""), top_k=top_k)
            local_payload = MappingInput(
                obligations=[obligation], policies=policies, controls=controls
            )
            result = self.call(local_payload)
            confidences.append(result.confidence)
            policy_ids = {policy["id"] for policy in policies}
            control_ids = {control["id"] for control in controls}
            for mapping in result.value.mappings:
                if mapping.obligation_id != obligation.get("id"):
                    self.logger.warning("Dropped mapping for unexpected obligation %s", mapping.obligation_id)
                    continue
                if mapping.policy_id is not None and mapping.policy_id not in policy_ids:
                    mapping.policy_id = None
                if mapping.control_id is not None and mapping.control_id not in control_ids:
                    mapping.control_id = None
                if float(getattr(mapping, "confidence_score", 0.0) or 0.0) < min_confidence:
                    continue
                accepted.append(mapping)
        confidence = sum(confidences) / len(confidences) if confidences else 0.3
        validated = MappingResult(mappings=accepted, overall_confidence=round(confidence, 2))
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
