from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SectionDefinition:
    id: str
    label: str
    description: str


@dataclass(frozen=True)
class SettingDefinition:
    section: str
    key: str
    label: str
    description: str
    type: str
    default: Any
    options: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    min: float | None = None
    max: float | None = None
    step: float | None = None
    pattern: str | None = None
    sensitive: bool = False
    requires_confirmation: bool = False
    resettable: bool = True
    env_var: str | None = None


def option(value: Any, label: str | None = None) -> dict[str, Any]:
    return {"value": value, "label": label or str(value).replace("_", " ").title()}


SECTIONS: tuple[SectionDefinition, ...] = (
    SectionDefinition("general", "General Settings", "Application identity, locale and contact details."),
    SectionDefinition("users", "User & Role Management", "Account defaults and self-service profile permissions."),
    SectionDefinition("sources", "Regulatory Sources", "Ingestion sources, upload limits and document acceptance rules."),
    SectionDefinition("ai", "AI & Agent Configuration", "Agent provider, retry policy and context limits."),
    SectionDefinition("documents", "Document Processing", "Extraction and chunking controls for uploaded documents."),
    SectionDefinition("rules", "Compliance Rules", "Disclaimers and rule enforcement for analysis."),
    SectionDefinition("risk", "Risk Scoring", "Confidence bands used to classify findings."),
    SectionDefinition("findings", "Findings Configuration", "Evidence and review thresholds applied to generated findings."),
    SectionDefinition("review", "Review Queue Configuration", "What reviewers see and how decisions are validated."),
    SectionDefinition("policies", "Policy & Control Management", "Mapping confidence and control linkage requirements."),
    SectionDefinition("actions", "Action Plan Configuration", "Task creation, ownership and deadline defaults."),
    SectionDefinition("notifications", "Notification Settings", "In-app notification events and delivery channels."),
    SectionDefinition("audit", "Audit Trail Settings", "Audit retention and payload handling."),
    SectionDefinition("integrations", "Integration Settings", "External provider selection and securely managed credentials."),
    SectionDefinition("reports", "Reports & Export Settings", "Report defaults, export limits and disclaimer policy."),
)


SETTINGS: tuple[SettingDefinition, ...] = (
    # General
    SettingDefinition("general", "application_name", "Application name", "Displayed by the API health and root endpoints.", "string", "ReguLens AI"),
    SettingDefinition("general", "support_email", "Support email", "Shown in notification messages and report headers.", "string", "support@regulens.local", pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    SettingDefinition("general", "default_timezone", "Default timezone", "Assigned to newly created user profiles.", "select", "UTC", options=(option("UTC"), option("Asia/Kolkata"), option("Europe/London"), option("America/New_York"))),
    SettingDefinition("general", "default_language", "Default language", "Assigned to newly created user profiles.", "select", "en", options=(option("en", "English"), option("hi", "Hindi"))),
    # Users and roles
    SettingDefinition("users", "self_service_profile", "Self-service profile editing", "Allow users to update their own profile details.", "boolean", True),
    SettingDefinition("users", "allow_email_change", "Allow email changes", "Allow users to change their own email address from profile settings.", "boolean", True),
    SettingDefinition("users", "default_role", "Default new-user role", "Role assigned to self-registered accounts.", "select", "VIEWER", options=(option("VIEWER"), option("CONTROL_OWNER"))),
    # Regulatory sources
    SettingDefinition("sources", "monitoring_enabled", "Source monitoring", "Permit URL-based regulatory source ingestion.", "boolean", False),
    SettingDefinition("sources", "allow_http_urls", "Allow HTTP source URLs", "Allow non-HTTPS source URLs. HTTPS is always preferred.", "boolean", False, requires_confirmation=True),
    SettingDefinition("sources", "max_upload_mb", "Maximum upload size (MB)", "Maximum accepted document size.", "number", 25, min=1, max=200, step=1),
    SettingDefinition("sources", "ingestion_confidence_threshold", "Ingestion confidence threshold", "Documents below this score require review before analysis.", "number", 0.65, min=0, max=1, step=0.01),
    # AI agents
    SettingDefinition("ai", "agents_enabled", "Enable AI agents", "When disabled, the analysis workflow stops before agent execution.", "boolean", True, requires_confirmation=True),
    SettingDefinition("ai", "provider", "LLM provider", "Provider selected for agent calls when available.", "select", "mock", options=(option("mock"), option("openai"))),
    SettingDefinition("ai", "agent_retries", "Agent retries", "Retries applied to workflow steps that use agents.", "integer", 1, min=0, max=5, step=1),
    SettingDefinition("ai", "max_context_chars", "Maximum context characters", "Upper bound for document text passed to extraction agents.", "integer", 12000, min=2000, max=100000, step=1000),
    # Document processing
    SettingDefinition("documents", "ocr_enabled", "Enable OCR", "Allow OCR fallback for scanned documents.", "boolean", True),
    SettingDefinition("documents", "ocr_dpi", "OCR resolution (DPI)", "Render resolution used by the OCR fallback.", "integer", 200, min=100, max=400, step=10),
    SettingDefinition("documents", "chunk_size", "Clause fallback chunk size", "Maximum chunk size when a document has no clause markers.", "integer", 1200, min=400, max=5000, step=100),
    SettingDefinition("documents", "clean_text", "Clean extracted text", "Normalise whitespace and control characters before extraction.", "boolean", True),
    # Compliance rules
    SettingDefinition("rules", "disclaimer", "Compliance disclaimer", "Included in generated reports and policy Q&A answers.", "textarea", "Advisory output only. Requires qualified human review; not legal advice."),
    SettingDefinition("rules", "auto_approval_forbidden", "Forbid automatic approval", "Prevent a non-reviewer from setting findings or actions to approved.", "boolean", True, requires_confirmation=True),
    # Risk scoring
    SettingDefinition("risk", "high_threshold", "High confidence threshold", "Scores at or above this value are classified HIGH.", "number", 0.85, min=0.5, max=1, step=0.01),
    SettingDefinition("risk", "medium_threshold", "Medium confidence threshold", "Scores at or above this value are classified MEDIUM.", "number", 0.65, min=0.3, max=1, step=0.01),
    SettingDefinition("risk", "confidence_cap", "Finding confidence cap", "Maximum confidence stored on a generated finding.", "number", 0.95, min=0.5, max=1, step=0.01),
    # Findings
    SettingDefinition("findings", "require_verified_citations", "Require verified citations", "Approval and rejection are blocked until citations are verified.", "boolean", True, requires_confirmation=True),
    SettingDefinition("findings", "human_review_below", "Human review below", "Findings under this confidence score are routed to human review.", "number", 0.65, min=0, max=1, step=0.01),
    SettingDefinition("findings", "max_open_per_obligation", "Maximum findings per obligation", "Cap on generated findings for a single obligation.", "integer", 1, min=1, max=10, step=1),
    # Review queue
    SettingDefinition("review", "max_items", "Queue size", "Maximum findings returned in the dashboard review queue.", "integer", 10, min=1, max=100, step=1),
    SettingDefinition("review", "include_unverified", "Include unverified citations", "Show citation-unverified findings in the review queue.", "boolean", True),
    SettingDefinition("review", "require_rejection_reason", "Require rejection reason", "A reason or comment is mandatory when rejecting a finding.", "boolean", True),
    # Policies and controls
    SettingDefinition("policies", "minimum_mapping_confidence", "Minimum mapping confidence", "Control mappings below this score are ignored.", "number", 0.35, min=0, max=1, step=0.01),
    SettingDefinition("policies", "require_control_for_high", "Require control for high severity", "High and critical findings must link to a control before approval.", "boolean", False, requires_confirmation=True),
    SettingDefinition("policies", "default_review_days", "Policy review interval (days)", "Default review interval recorded in report metadata.", "integer", 180, min=30, max=730, step=30),
    # Action plans
    SettingDefinition("actions", "default_due_days", "Default remediation days", "Fallback deadline when AI does not propose one.", "integer", 30, min=1, max=365, step=1),
    SettingDefinition("actions", "auto_assign_owners", "Auto-assign owners", "Assign drafts to an active user matching the responsible role.", "boolean", True),
    SettingDefinition("actions", "require_evidence", "Require evidence description", "Reject generated tasks without an evidence requirement.", "boolean", True),
    # Notifications
    SettingDefinition("notifications", "enabled", "Enable notifications", "Allow the application to create in-app notifications.", "boolean", True),
    SettingDefinition("notifications", "events", "Notification events", "Event types eligible for notification delivery.", "list", ["REVIEW_DECIDED", "CONFIG_CHANGED"], requires_confirmation=True),
    SettingDefinition("notifications", "channels", "Delivery channels", "Channels enabled for notification delivery.", "list", ["in_app"]),
    # Audit
    SettingDefinition("audit", "retention_days", "Audit retention (days)", "Audit entries older than this are excluded from audit queries.", "integer", 365, min=30, max=3650, step=30),
    SettingDefinition("audit", "redact_payloads", "Redact audit payloads", "Replace audit payload values with a redaction marker.", "boolean", False, requires_confirmation=True),
    SettingDefinition("audit", "include_configuration_changes", "Audit configuration changes", "Record configuration updates in the audit trail.", "boolean", True, requires_confirmation=True),
    # Integrations
    SettingDefinition("integrations", "retrieval_top_k", "Policy retrieval count", "Number of policies and controls retrieved for each obligation.", "integer", 5, min=1, max=20, step=1),
    SettingDefinition("integrations", "api_key", "LLM API key", "Stored securely as OPENAI_API_KEY; never returned by the API.", "secret", "", sensitive=True, resettable=False, env_var="OPENAI_API_KEY"),
    # Reports
    SettingDefinition("reports", "default_page_size", "Default page size", "Default number of rows in report responses.", "integer", 20, min=5, max=200, step=5),
    SettingDefinition("reports", "max_export_rows", "Maximum export rows", "Upper bound for rows included in an export.", "integer", 5000, min=100, max=100000, step=100),
    SettingDefinition("reports", "include_disclaimer", "Include disclaimer", "Include the configured compliance disclaimer in reports.", "boolean", True),
)


def definitions_for(section: str) -> tuple[SettingDefinition, ...]:
    return tuple(item for item in SETTINGS if item.section == section)
