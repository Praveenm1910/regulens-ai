from __future__ import annotations

from ai_contracts import RiskContract, RiskResult

from .base_agent import SAFETY_PREFIX, AgentResult, BaseAgent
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

    def run(
        self, payload: RiskAssessmentInput, *, min_confidence: float = 0.0, high_confidence_threshold: float = 1.0
    ) -> AgentResult[RiskResult]:
        result = self.call(payload)
        allowed = {obligation["id"] for obligation in payload.obligations}
        risks: list[RiskContract] = [
            risk
            for risk in result.value.risks
            if risk.obligation_id in allowed
            and float(getattr(risk, "confidence_score", 0.0) or 0.0) >= min_confidence
        ]
        for risk in risks:
            confidence = float(getattr(risk, "confidence_score", 0.0) or 0.0)
            if confidence < high_confidence_threshold and str(risk.severity) in {"CRITICAL", "HIGH"}:
                risk.severity = "MEDIUM"
                risk.rationale = f"{risk.rationale} Severity capped by configured confidence threshold.".strip()
        validated = RiskResult(risks=risks, overall_confidence=result.value.overall_confidence)
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
