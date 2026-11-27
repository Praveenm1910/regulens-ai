from __future__ import annotations

from ai_contracts import ObligationContract, ObligationExtractionResult

from ..document_processing.text_cleaner import normalise_for_comparison
from .base_agent import SAFETY_PREFIX, AgentResult, BaseAgent
from .inputs import ObligationExtractionInput

SYSTEM_PROMPT = (
    SAFETY_PREFIX
    + "\nExtract only requirements actually stated in the supplied clauses. "
    "An explicit deadline must be copied from the source into deadline_basis; otherwise set both to null. "
    "If a deadline requires legal interpretation, set needs_officer_review=true and leave deadline null."
)


class ObligationExtractionAgent(BaseAgent):
    agent_name = "obligation_extraction"
    task = "obligation_extraction"
    output_model = ObligationExtractionResult
    system_prompt = SYSTEM_PROMPT

    def run(self, payload: ObligationExtractionInput) -> AgentResult[ObligationExtractionResult]:
        result = self.call(payload)
        allowed = {clause.id: clause.clause_text for clause in payload.clauses}
        accepted: list[ObligationContract] = []
        dropped = 0
        for item in result.value.obligations:
            source = allowed.get(item.clause_id)
            if source is None:
                dropped += 1
                self.logger.warning("Dropped obligation with unknown clause_id=%s", item.clause_id)
                continue
            if normalise_for_comparison(item.obligation_text)[:120] not in normalise_for_comparison(source):
                dropped += 1
                self.logger.warning("Dropped obligation not grounded in clause %s", item.clause_id)
                continue
            # Never accept a deadline without an exact source basis.
            basis = (item.deadline_basis or "").strip()
            if item.explicit_deadline and (not basis or normalise_for_comparison(basis) not in normalise_for_comparison(source)):
                item.explicit_deadline = None
                item.deadline_basis = None
                item.needs_officer_review = True
            if item.deadline_basis and not item.explicit_deadline:
                item.needs_officer_review = True
            accepted.append(item)
        validated = ObligationExtractionResult(
            obligations=accepted,
            overall_confidence=result.value.overall_confidence,
            notes=f"{result.value.notes} Dropped {dropped} ungrounded output(s).",
        )
        warnings = [f"Dropped {dropped} ungrounded obligation(s)"] if dropped else []
        return AgentResult(
            value=validated,
            confidence=validated.overall_confidence,
            agent=self.agent_name,
            provider=self.provider.name,
            warnings=warnings,
        )
