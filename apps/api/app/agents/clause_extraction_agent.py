from __future__ import annotations

from ai_contracts import ClauseExtractionResult

from ..document_processing import split_clauses
from .base_agent import AgentResult, BaseAgent
from .inputs import ClauseExtractionInput


class ClauseExtractionAgent(BaseAgent):
    agent_name = "clause_extraction"
    task = "clause_extraction"
    output_model = ClauseExtractionResult

    def run(self, payload: ClauseExtractionInput) -> AgentResult[ClauseExtractionResult]:
        return self.run_text(payload.text, None, payload.page_starts)

    def run_text(
        self,
        text: str,
        pages: list[str] | None = None,
        page_starts: list[tuple[int, int]] | None = None,
        *,
        max_chars: int = 12000,
        fallback_chunk_size: int = 1200,
    ) -> AgentResult[ClauseExtractionResult]:
        if page_starts is None and pages:
            page_starts = []
            cursor = 0
            for number, page in enumerate(pages, start=1):
                page_starts.append((cursor, number))
                cursor += len(page) + 2
        spans = split_clauses(text, page_starts, fallback_chunk_size=fallback_chunk_size)
        clauses = [
            {
                "clause_number": span.clause_number,
                "page_number": span.page_number,
                "clause_text": span.clause_text[:max_chars],
                "source_start_offset": span.start_offset,
                "source_end_offset": span.end_offset,
            }
            for span in spans
        ]
        # The provider validates but cannot add or reword clauses: source text
        # always comes from the deterministic splitter.
        result = self.call(ClauseExtractionInput(text=text[:max_chars], page_starts=page_starts or []))
        validated = ClauseExtractionResult(
            clauses=[clause for clause in clauses if clause["clause_text"].strip()],
            confidence=result.value.confidence,
        )
        return AgentResult(
            value=validated,
            confidence=validated.confidence,
            agent=self.agent_name,
            provider=self.provider.name,
        )
