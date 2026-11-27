"""Independent AI agents. Each agent has a typed input, typed output and a system prompt."""

from .action_plan_agent import ActionPlanAgent
from .base_agent import AgentResult, BaseAgent
from .clause_extraction_agent import ClauseExtractionAgent
from .compliance_qa_agent import ComplianceQAAgent
from .gap_analysis_agent import GapAnalysisAgent
from .ingestion_agent import IngestionAgent
from .obligation_extraction_agent import ObligationExtractionAgent
from .policy_mapping_agent import PolicyMappingAgent
from .risk_assessment_agent import RiskAssessmentAgent

__all__ = [
    "ActionPlanAgent",
    "AgentResult",
    "BaseAgent",
    "ClauseExtractionAgent",
    "ComplianceQAAgent",
    "GapAnalysisAgent",
    "IngestionAgent",
    "ObligationExtractionAgent",
    "PolicyMappingAgent",
    "RiskAssessmentAgent",
]
