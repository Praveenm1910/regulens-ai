from __future__ import annotations

from ai_contracts import RiskContract, RiskResult

from .base_agent import AgentResult, BaseAgent, SAFETY_PREFIX
from .inputs import RiskAssessmentInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nPropose an advisory severity (CRITICAL/HIGH/MEDIUM/LOW) considering regulatory impact, "
    "data sensitivity, business impact, implementation status and deadline proximity. "
    "Always state that the severity is advisory and not a verified legal assessment."
)


class RiskAssessmentAgent(BaseAgent):
    agent_name = "risk_assessment"
    task = "risk_assessment"
    output_model = RiskResult
    system_prompt = SYSTEM_PROMPT

    def run(self, payload: RiskAssessmentInput) -> AgentResult[RiskResult]:
        result = self.call(payload)
        allowed = {obligation["id"] for obligation in payload.obligations}
        risks: list[RiskContract] = [risk for risk in result.value.risks if risk.obligation_id in allowed]
        validated = RiskResult(risks=risks, overall_confidence=result.value.overall_confidence)
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
