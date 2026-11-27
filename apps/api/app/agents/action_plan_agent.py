from __future__ import annotations

from ai_contracts import ActionContract, ActionPlanResult

from .base_agent import SAFETY_PREFIX, AgentResult, BaseAgent
from .inputs import ActionPlanInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nDraft corrective actions. Each action must reference a supplied finding and its regulatory clause. "
    "Actions are drafts and become official assignments only after compliance officer approval. "
    "Never invent an owner name or a regulatory deadline; use owner_role and leave suggested_due_date null if unknown."
)


class ActionPlanAgent(BaseAgent):
    agent_name = "action_plan_generation"
    task = "action_plan_generation"
    output_model = ActionPlanResult
    system_prompt = SYSTEM_PROMPT

    def run(self, payload: ActionPlanInput) -> AgentResult[ActionPlanResult]:
        result = self.call(payload)
        allowed = {finding["id"] for finding in payload.findings}
        actions: list[ActionContract] = [
            action for action in result.value.actions if action.finding_id in allowed and action.title.strip()
        ]
        validated = ActionPlanResult(actions=actions, overall_confidence=result.value.overall_confidence)
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
