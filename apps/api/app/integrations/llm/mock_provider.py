from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from typing import TypeVar

from ai_contracts import (
    ActionContract,
    ActionPlanResult,
    ClauseExtractionResult,
    DocumentMetadataContract,
    GapContract,
    GapResult,
    MappingContract,
    MappingResult,
    ObligationContract,
    ObligationExtractionResult,
    QAAnswerContract,
    RiskContract,
    RiskResult,
)
from pydantic import BaseModel

from ...core.exceptions import LLMProviderError
from ...utils.rules import get_rules
from .base_provider import LLMProvider

T = TypeVar("T", bound=BaseModel)

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "shall", "must", "any", "all", "are",
    "was", "were", "will", "into", "such", "under", "shall", "not", "its", "has", "have", "per",
    "within", "before", "after", "each", "their", "which", "about", "also", "when", "where", "than",
}


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOPWORDS and len(word) > 2}


def _similarity(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _payload(user_prompt: str) -> dict:
    try:
        start = user_prompt.index("{")
        return json.loads(user_prompt[start:])
    except (ValueError, json.JSONDecodeError) as exc:
        raise LLMProviderError("Mock provider requires a JSON input payload") from exc


class MockLLMProvider(LLMProvider):
    """Deterministic offline provider for demos and tests.

    It performs transparent lexical/rule-based processing on data supplied by
    the caller and never invents facts, citations, deadlines or policy content.
    The production path is the configurable OpenAI provider.
    """

    name = "mock"

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        task: str,
        temperature: float = 0.0,
    ) -> T:
        data = _payload(user_prompt)
        handlers = {
            "document_metadata": self._metadata,
            "clause_extraction": self._clauses,
            "obligation_extraction": self._obligations,
            "policy_mapping": self._mapping,
            "gap_analysis": self._gaps,
            "risk_assessment": self._risks,
            "action_plan_generation": self._action_plan,
            "compliance_qa": self._qa,
        }
        handler = handlers.get(task)
        if handler is None:
            raise LLMProviderError(f"Mock provider has no handler for task '{task}'")
        result = handler(data)
        try:
            return response_model.model_validate(result)
        except Exception as exc:  # pragma: no cover - defensive
            raise LLMProviderError(f"Mock output failed validation for {task}: {exc}") from exc

    def _metadata(self, data: dict) -> dict:
        text = data.get("text", "")
        rules = get_rules()
        title_match = re.search(r"(?im)^(.{5,120}(?:circular|notification|guidelines|act|rules|framework).{0,80})$", text)
        number_match = re.search(r"(?:circular|notification|no\.?|ref\.?)\s*[:#]?\s*([A-Za-z0-9/\-]{3,40})", text, re.I)
        date_match = re.search(r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})", text)
        return DocumentMetadataContract(
            regulator=data.get("regulator") or "UNSPECIFIED",
            document_title=(title_match.group(1).strip() if title_match else data.get("fallback_title") or "Untitled regulatory document"),
            circular_number=number_match.group(1) if number_match else data.get("circular_number"),
            document_type=data.get("document_type") or "CIRCULAR",
            publication_date=self._parse_date(date_match.group(1)) if date_match else None,
            effective_date=None,
            summary=f"Deterministically extracted metadata from {len(text)} characters. {rules['disclaimer']}",
        ).model_dump()

    @staticmethod
    def _parse_date(value: str) -> date | None:
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
        return None

    def _clauses(self, data: dict) -> dict:
        # Clause boundaries are created by the deterministic splitter. The
        # provider only validates and returns them; it cannot add new text.
        return ClauseExtractionResult(clauses=data.get("clauses", []), confidence=0.9).model_dump()

    def _obligations(self, data: dict) -> dict:
        rules = get_rules()
        clauses = data.get("clauses", [])
        obligations: list[ObligationContract] = []
        for clause in clauses:
            text = clause.get("clause_text", "")
            for sentence in re.split(r"(?<=[.;])\s+", text):
                sentence = sentence.strip()
                if len(sentence) < 25:
                    continue
                markers = [m for m in rules["obligation_markers"] if m in sentence.lower()]
                if not markers:
                    continue
                deadline, basis = self._deadline(sentence)
                confidence = 0.88 if len(sentence) > 60 and markers else 0.68
                needs_review = confidence < 0.85 or bool(deadline and not basis)
                obligations.append(
                    ObligationContract(
                        clause_id=int(clause["id"]),
                        obligation_text=sentence[:2000],
                        obligation_type=self._obligation_type(sentence),
                        responsible_role=self._role(sentence),
                        explicit_deadline=deadline,
                        deadline_basis=basis,
                        applicability_conditions=[],
                        required_evidence=[],
                        confidence_score=confidence,
                        explanation=(
                            "Deterministic offline extraction from the stored clause. "
                            "AI-generated interpretations require qualified compliance review."
                        ),
                        needs_officer_review=needs_review,
                    )
                )
        confidence = 0.82 if obligations else 0.3
        return ObligationExtractionResult(
            obligations=[o.model_dump(mode="json") for o in obligations],
            overall_confidence=confidence,
            notes="Mock provider: rule-based extraction, no external API call.",
        ).model_dump()

    def _deadline(self, text: str) -> tuple[date | None, str | None]:
        rules = get_rules()
        for pattern in rules["deadline_patterns"]:
            match = re.search(pattern, text, re.I)
            if not match:
                continue
            basis = match.group(0)
            if re.match(r"\d+\s+(day|week|month|hour)", basis, re.I):
                number = int(re.search(r"\d+", basis).group())
                if "hour" in basis.lower():
                    delta = timedelta(hours=number)
                elif "week" in basis.lower():
                    delta = timedelta(weeks=number)
                elif "month" in basis.lower():
                    delta = timedelta(days=30 * number)
                else:
                    delta = timedelta(days=number)
                return date.today() + delta, basis
            parsed = self._parse_date(match.group(1))
            if parsed:
                return parsed, basis
        return None, None

    @staticmethod
    def _obligation_type(text: str) -> str:
        lowered = text.lower()
        for key, terms in {
            "DISCLOSURE": ["disclose", "publish", "intimate", "report to"],
            "RECORDKEEPING": ["maintain", "preserve", "records", "register"],
            "REPORTING": ["submit", "filing", "return", "report"],
            "RISK_MANAGEMENT": ["risk", "cyber", "incident", "security"],
            "TRAINING": ["training", "awareness"],
            "PROCESS": ["implement", "establish", "process", "policy"],
        }.items():
            if any(term in lowered for term in terms):
                return key
        return "OTHER"

    @staticmethod
    def _role(text: str) -> str:
        lowered = text.lower()
        if "board" in lowered:
            return "Board of Directors"
        if "cyber" in lowered or "security" in lowered or "it " in lowered:
            return "IT / Information Security"
        if "hr" in lowered or "employee" in lowered:
            return "Human Resources"
        if "finance" in lowered or "account" in lowered:
            return "Finance"
        return "Compliance Officer"

    def _mapping(self, data: dict) -> dict:
        policies = data.get("policies", [])
        controls = data.get("controls", [])
        mappings = []
        for obligation in data.get("obligations", []):
            text = obligation.get("obligation_text", "")
            best_policy = max(policies, key=lambda p: _similarity(text, p.get("content", "")), default=None)
            best_control = max(controls, key=lambda c: _similarity(text, c.get("description", "")), default=None)
            policy_score = _similarity(text, best_policy.get("content", "")) if best_policy else 0.0
            control_score = _similarity(text, best_control.get("description", "")) if best_control else 0.0
            status = "NEEDS_REVIEW"
            if max(policy_score, control_score) >= 0.3:
                status = "PARTIALLY_COVERED"
                if policy_score >= 0.5 and control_score >= 0.45 and best_control.get("implementation_status") == "IMPLEMENTED":
                    status = "COVERED"
            elif policies or controls:
                status = "NOT_COVERED"
            rationale = (
                f"Lexical similarity: policy={policy_score:.2f}, control={control_score:.2f}. "
                "A similar phrase is not evidence of complete compliance; officer review is required."
            )
            mappings.append(
                MappingContract(
                    obligation_id=int(obligation["id"]),
                    policy_id=best_policy.get("id") if policy_score >= 0.12 else None,
                    control_id=best_control.get("id") if control_score >= 0.12 else None,
                    mapping_status=status,
                    rationale=rationale,
                    evidence_reference=best_control.get("evidence_reference") if control_score >= 0.3 else None,
                    matched_text=best_policy.get("policy_name") if policy_score >= 0.3 else None,
                    confidence_score=round(min(0.92, max(0.35, max(policy_score, control_score) + 0.35)), 2),
                ).model_dump()
            )
        return MappingResult(
            mappings=[m.model_dump() for m in mappings],
            overall_confidence=0.8 if mappings else 0.3,
        ).model_dump()

    def _gaps(self, data: dict) -> dict:
        rules = get_rules()
        gaps = []
        for mapping in data.get("mappings", []):
            if mapping.get("mapping_status") not in {"NOT_COVERED", "PARTIALLY_COVERED", "NEEDS_REVIEW"}:
                continue
            obligation = next(
                (o for o in data.get("obligations", []) if o.get("id") == mapping.get("obligation_id")), {}
            )
            missing = []
            if not mapping.get("policy_id"):
                missing.append("No matching approved internal policy section")
            if not mapping.get("control_id"):
                missing.append("No matching control in the control register")
            if mapping.get("mapping_status") == "PARTIALLY_COVERED":
                missing.append("Existing coverage is incomplete; evidence and ownership must be confirmed")
            gap_type = (
                "MISSING_POLICY" if not mapping.get("policy_id") and not mapping.get("control_id")
                else "MISSING_CONTROL" if not mapping.get("control_id")
                else "INCOMPLETE_CONTROL"
            )
            gaps.append(
                GapContract(
                    obligation_id=int(mapping["obligation_id"]),
                    policy_id=mapping.get("policy_id"),
                    control_id=mapping.get("control_id"),
                    gap_description=(
                        f"Obligation '{obligation.get('obligation_text', '')[:180]}' is "
                        f"{mapping.get('mapping_status', '').replace('_', ' ').lower()}. "
                        + "; ".join(missing)
                        + f". {rules['disclaimer']}"
                    ),
                    gap_type=gap_type,
                    missing_requirements=missing,
                    rationale=mapping.get("rationale", ""),
                ).model_dump()
            )
        return GapResult(gaps=[g.model_dump() for g in gaps], overall_confidence=0.78).model_dump()

    def _risks(self, data: dict) -> dict:
        rules = get_rules()
        risks = []
        obligations = {o.get("id"): o for o in data.get("obligations", [])}
        for gap in data.get("gaps", []):
            obligation = obligations.get(gap.get("obligation_id"), {})
            text = f"{obligation.get('obligation_text', '')} {gap.get('gap_description', '')}".lower()
            severity = "MEDIUM"
            matched: list[str] = []
            for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
                hits = [word for word in rules["severity_keywords"][level] if word in text]
                if hits:
                    severity = level
                    matched = hits
                    break
            if obligation.get("explicit_deadline") and severity in {"LOW", "MEDIUM"}:
                severity = "HIGH"
                matched.append("explicit regulatory deadline")
            risks.append(
                RiskContract(
                    obligation_id=int(gap["obligation_id"]),
                    severity=severity,
                    rationale=(
                        f"Advisory rule-based severity from keywords {matched or ['default medium']}; "
                        "implementation status and deadline proximity considered. "
                        "This is not a verified legal or regulatory assessment."
                    ),
                    regulatory_impact="Potential supervisory finding if obligation remains unaddressed",
                    data_sensitivity="To be confirmed by control owner",
                    business_impact="Operational remediation may be required",
                    deadline_proximity="Explicit deadline" if obligation.get("explicit_deadline") else "No explicit deadline in source",
                    confidence_score=0.7 if matched else 0.55,
                ).model_dump()
            )
        return RiskResult(risks=[r.model_dump() for r in risks], overall_confidence=0.75).model_dump()

    def _action_plan(self, data: dict) -> dict:
        actions = []
        for finding in data.get("findings", []):
            gap = finding.get("gap_description", "")
            actions.append(
                ActionContract(
                    finding_id=int(finding["id"]),
                    title=f"Remediate: {gap[:90]}",
                    description=(
                        f"Draft corrective action for finding #{finding['id']}: {gap}. "
                        "Confirm scope, owner and evidence with the compliance officer before approval."
                    ),
                    owner_role=finding.get("responsible_role") or "Compliance Officer",
                    suggested_due_date=None,
                    priority=finding.get("severity", "MEDIUM"),
                    required_evidence=["Updated policy or control record", "Implementation evidence", "Officer approval record"],
                    source_clause_reference=finding.get("clause_reference", ""),
                    confidence_score=0.7,
                ).model_dump(mode="json")
            )
        return ActionPlanResult(actions=[a.model_dump() for a in actions], overall_confidence=0.7).model_dump()

    def _qa(self, data: dict) -> dict:
        question = data.get("question", "")
        sources = data.get("sources", [])
        ranked = sorted(sources, key=lambda s: _similarity(question, s.get("text", "")), reverse=True)
        best = ranked[0] if ranked else None
        score = _similarity(question, best.get("text", "")) if best else 0.0
        if not best or score < 0.06:
            return QAAnswerContract(
                answer="Insufficient approved internal evidence to answer this question. Please consult the compliance team.",
                citations=[],
                insufficient_evidence=True,
            ).model_dump()
        excerpt = " ".join(best["text"].split())[:600]
        return QAAnswerContract(
            answer=(
                f"Approved internal source '{best.get('title')}' states: {excerpt}\n\n"
                "This is a plain-language extract only. Confirm applicability with a compliance officer."
            ),
            citations=[f"{best.get('title')} (section {best.get('id')})"],
            insufficient_evidence=False,
        ).model_dump()
