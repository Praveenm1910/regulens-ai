from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from ..agents import GapAnalysisAgent, PolicyMappingAgent, RiskAssessmentAgent
from ..agents.inputs import GapAnalysisInput, MappingInput, RiskAssessmentInput
from ..core.exceptions import ProcessingError
from ..models import Finding, Obligation, User
from ..models.enums import ProcessingStatus
from ..orchestration import (
    WorkflowContext,
    WorkflowRunner,
    build_regulatory_workflow,
)
from ..repositories import ObligationRepository
from ..retrieval import EmbeddingService, PolicyRetriever
from .action_plan_service import ActionPlanService
from .configuration_service import ConfigurationService
from .finding_service import FindingService
from .regulation_service import RegulationService

logger = logging.getLogger(__name__)


class WorkflowService:
    """Composes services into the configurable regulatory pipeline."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.runner = WorkflowRunner(db)
        self.regulations = RegulationService(db)
        self.obligations = ObligationRepository(db)
        self.findings = FindingService(db)
        self.actions = ActionPlanService(db)
        self.config = ConfigurationService(db)
        self.provider = self.config.llm_provider()

    def run_analysis(
        self,
        document_id: int,
        user: User,
        *,
        obligation_ids: list[int] | None = None,
        create_actions: bool = True,
    ) -> dict:
        if not self.config.value("ai.agents_enabled", True):
            raise ProcessingError("AI agents are disabled by configuration")
        document = self.regulations.get(document_id)
        if document.processing_status == ProcessingStatus.FAILED:
            raise ProcessingError("Cannot analyse a failed document")
        context = WorkflowContext(
            document_id=document_id,
            data={
                "requested_by": user.id,
                "obligation_ids": obligation_ids or [],
                "create_actions": create_actions,
            },
        )

        def step_ingestion(ctx: WorkflowContext) -> WorkflowContext:
            doc = self.regulations.process_document(document_id, user)
            if doc.processing_status == ProcessingStatus.FAILED:
                raise ProcessingError(doc.extraction_error or "Ingestion failed")
            ctx.set("document_ingestion", {"status": doc.processing_status.value, "title": doc.document_title})
            return ctx

        def step_clauses(ctx: WorkflowContext) -> WorkflowContext:
            clauses = self.regulations.clauses(document_id)
            ctx.set("clause_extraction", {"count": len(clauses), "clause_ids": [clause.id for clause in clauses]})
            return ctx

        def step_obligations(ctx: WorkflowContext) -> WorkflowContext:
            created = self.regulations.extract_obligations(document_id, user)
            all_obligations = self.obligations.list_for_document(document_id)
            selected = [
                obligation
                for obligation in all_obligations
                if not ctx.data["obligation_ids"] or obligation.id in ctx.data["obligation_ids"]
            ]
            ctx.set(
                "obligation_extraction",
                {
                    "created": len(created),
                    "obligation_ids": [obligation.id for obligation in selected],
                },
            )
            return ctx

        def selected_obligations(ctx: WorkflowContext) -> list[Obligation]:
            ids = ctx.get("obligation_extraction", {}).get("obligation_ids", [])
            return [self.obligations.get_or_fail(oid) for oid in ids]

        def step_policy_retrieval(ctx: WorkflowContext) -> WorkflowContext:
            retriever = PolicyRetriever(self.db, EmbeddingService(self.db))
            policies, controls = [], []
            for obligation in selected_obligations(ctx):
                p, c = retriever.retrieve(
                    obligation.obligation_text,
                    top_k=int(self.config.value("integrations.retrieval_top_k", 5)),
                )
                policies.extend(p)
                controls.extend(c)
            ctx.set("policy_retrieval", {"policies": policies, "controls": controls})
            return ctx

        def step_control_mapping(ctx: WorkflowContext) -> WorkflowContext:
            obligations = selected_obligations(ctx)
            payload = MappingInput(
                obligations=[
                    {
                        "id": obligation.id,
                        "obligation_text": obligation.obligation_text,
                        "required_evidence": obligation.required_evidence,
                    }
                    for obligation in obligations
                ],
                policies=ctx.get("policy_retrieval", {}).get("policies", []),
                controls=ctx.get("policy_retrieval", {}).get("controls", []),
            )
            result = PolicyMappingAgent(self.db, self.provider).run(
                payload,
                min_confidence=float(self.config.value("policies.minimum_mapping_confidence", 0.35)),
                top_k=int(self.config.value("integrations.retrieval_top_k", 5)),
            )
            ctx.set(
                "control_mapping",
                {
                    "mappings": [mapping.model_dump(mode="json") for mapping in result.value.mappings],
                    "confidence": result.confidence,
                },
            )
            return ctx

        def step_gap_analysis(ctx: WorkflowContext) -> WorkflowContext:
            obligations = selected_obligations(ctx)
            result = GapAnalysisAgent(self.provider).run(
                GapAnalysisInput(
                    obligations=[
                        {"id": obligation.id, "obligation_text": obligation.obligation_text}
                        for obligation in obligations
                    ],
                    mappings=ctx.get("control_mapping", {}).get("mappings", []),
                ),
                min_confidence=float(self.config.value("risk.medium_threshold", 0.65)),
            )
            created = self.findings.persist_analysis(
                obligations=obligations,
                mappings=ctx.get("control_mapping", {}).get("mappings", []),
                gaps=[gap.model_dump(mode="json") for gap in result.value.gaps],
                risks=[],
                user=user,
            )
            ctx.set(
                "gap_analysis",
                {
                    "gaps": [gap.model_dump(mode="json") for gap in result.value.gaps],
                    "finding_ids": [finding.id for finding in created],
                },
            )
            return ctx

        def step_risk(ctx: WorkflowContext) -> WorkflowContext:
            obligations = selected_obligations(ctx)
            gaps = ctx.get("gap_analysis", {}).get("gaps", [])
            result = RiskAssessmentAgent(self.provider).run(
                RiskAssessmentInput(
                    obligations=[
                        {
                            "id": obligation.id,
                            "obligation_text": obligation.obligation_text,
                            "explicit_deadline": obligation.explicit_deadline.isoformat()
                            if obligation.explicit_deadline
                            else None,
                        }
                        for obligation in obligations
                    ],
                    gaps=gaps,
                ),
                min_confidence=float(self.config.value("risk.medium_threshold", 0.65)),
                high_confidence_threshold=float(self.config.value("risk.high_threshold", 0.85)),
            )
            by_obligation = {risk.obligation_id: risk for risk in result.value.risks}
            finding_ids = ctx.get("gap_analysis", {}).get("finding_ids", [])
            for finding_id in finding_ids:
                finding = self.db.get(Finding, finding_id)
                risk = by_obligation.get(finding.obligation_id)
                if finding and risk:
                    finding.severity = risk.severity
                    finding.rationale = f"{finding.rationale or ''} {risk.rationale}".strip()
                    finding.confidence_score = round(min(finding.confidence_score, risk.confidence_score), 2)
            self.db.commit()
            ctx.set("risk_assessment", {"risks": [risk.model_dump(mode="json") for risk in result.value.risks]})
            return ctx

        def step_actions(ctx: WorkflowContext) -> WorkflowContext:
            if not ctx.data.get("create_actions", True):
                ctx.set("action_plan_generation", {"skipped": True})
                return ctx
            findings = [
                finding
                for finding_id in ctx.get("gap_analysis", {}).get("finding_ids", [])
                if (finding := self.db.get(Finding, finding_id)) is not None
            ]
            created = self.actions.generate(findings, user)
            ctx.set("action_plan_generation", {"created": len(created), "action_ids": [item.id for item in created]})
            return ctx

        def step_citations(ctx: WorkflowContext) -> WorkflowContext:
            from .citation_service import CitationService

            service = CitationService(self.db)
            statuses = []
            for finding_id in ctx.get("gap_analysis", {}).get("finding_ids", []):
                finding = self.db.get(Finding, finding_id)
                if finding is None:
                    continue
                verified, reason = service.verify_obligation(finding.obligation)
                finding.citation_status = "VERIFIED" if verified else "CITATION_UNVERIFIED"
                if not verified and finding.review_status != "REJECTED":
                    finding.review_status = "CITATION_UNVERIFIED"
                statuses.append({"finding_id": finding_id, "verified": verified, "reason": reason})
            self.db.commit()
            ctx.set("citation_verification", {"results": statuses})
            return ctx

        def step_human_review(ctx: WorkflowContext) -> WorkflowContext:
            ctx.set(
                "human_review",
                {
                    "status": "PENDING_HUMAN_REVIEW",
                    "note": "No finding or action is approved automatically.",
                },
            )
            return ctx

        handlers: dict[str, Callable[[WorkflowContext], WorkflowContext]] = {
            "document_ingestion": step_ingestion,
            "clause_extraction": step_clauses,
            "obligation_extraction": step_obligations,
            "policy_retrieval": step_policy_retrieval,
            "control_mapping": step_control_mapping,
            "gap_analysis": step_gap_analysis,
            "risk_assessment": step_risk,
            "action_plan_generation": step_actions,
            "citation_verification": step_citations,
            "human_review": step_human_review,
        }
        definition = build_regulatory_workflow(handlers)
        retries = int(self.config.value("ai.agent_retries", 1))
        agent_steps = {
            "document_ingestion", "clause_extraction", "obligation_extraction", "policy_retrieval",
            "control_mapping", "gap_analysis", "risk_assessment", "action_plan_generation", "citation_verification",
        }
        for step in definition.steps:
            if step.name in agent_steps:
                step.retries = retries
        completed = self.runner.run(definition, context)
        return {
            "document_id": document_id,
            "workflow_run_id": completed.run_id,
            "status": completed.get("workflow", {}).get("status"),
            "errors": completed.errors,
            "finding_ids": completed.get("gap_analysis", {}).get("finding_ids", []),
            "action_ids": completed.get("action_plan_generation", {}).get("action_ids", []),
            "pending_human_review": completed.get("human_review", {}).get("status") == "PENDING_HUMAN_REVIEW",
        }
