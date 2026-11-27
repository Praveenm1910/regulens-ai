from __future__ import annotations

from ai_contracts import GapContract, GapResult

from .base_agent import SAFETY_PREFIX, AgentResult, BaseAgent
from .inputs import GapAnalysisInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nIdentify missing requirements, incomplete controls, outdated policies and missing evidence. "
    "Every gap must reference an obligation supplied in the input and explain the specific shortfall."
)


class GapAnalysisAgent(BaseAgent):
    agent_name = "gap_analysis"
    task = "gap_analysis"
    output_model = GapResult
    system_prompt = SYSTEM_PROMPT

    def run(self, payload: GapAnalysisInput, *, min_confidence: float = 0.0) -> AgentResult[GapResult]:
        result = self.call(payload)
        allowed = {obligation["id"] for obligation in payload.obligations}
        gaps: list[GapContract] = [
            gap
            for gap in result.value.gaps
            if gap.obligation_id in allowed
            and gap.gap_description.strip()
            and float(getattr(gap, "confidence_score", 0.0) or 0.0) >= min_confidence
        ]
        validated = GapResult(gaps=gaps, overall_confidence=result.value.overall_confidence)
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
