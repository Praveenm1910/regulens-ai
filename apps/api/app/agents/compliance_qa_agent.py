from __future__ import annotations

from ai_contracts import QAAnswerContract

from .base_agent import AgentResult, BaseAgent, SAFETY_PREFIX
from .inputs import QAInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nAnswer only from the supplied approved internal policy and control excerpts. "
    "Cite exact internal source labels. If the excerpts do not answer the question, say evidence is insufficient. "
    "Never invent organisational policy."
)


class ComplianceQAAgent(BaseAgent):
    agent_name = "compliance_qa"
    task = "compliance_qa"
    output_model = QAAnswerContract
    system_prompt = SYSTEM_PROMPT

    def run(self, payload: QAInput) -> AgentResult[QAAnswerContract]:
        result = self.call(payload)
        if result.value.insufficient_evidence:
            result.value.answer = (
                "Insufficient approved internal evidence to answer this question. "
                "Please consult the compliance team."
            )
        return AgentResult(
            value=result.value,
            confidence=0.7 if not result.value.insufficient_evidence else 0.3,
            agent=self.agent_name,
            provider=self.provider.name,
        )
