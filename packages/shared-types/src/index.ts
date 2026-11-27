/** Shared API and domain types used by the web app and external integrations. */
export type Role = 'ADMIN' | 'COMPLIANCE_OFFICER' | 'CONTROL_OWNER' | 'VIEWER';
export type Severity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type MappingStatus = 'COVERED' | 'PARTIALLY_COVERED' | 'NOT_COVERED' | 'NEEDS_REVIEW';
export type ReviewStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'NEEDS_REANALYSIS' | 'CITATION_UNVERIFIED';
export type ProcessingStatus = 'UPLOADED' | 'PROCESSING' | 'COMPLETED' | 'FAILED' | 'NEEDS_REVIEW';

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Citation {
  document_id: number;
  clause_id: number;
  regulator: string;
  document_title: string;
  circular_number: string | null;
  clause_number: string;
  page_number: number | null;
  exact_source_text: string;
  source_url: string | null;
  verified: boolean;
}

export interface Regulation {
  id: number;
  regulator: string;
  document_title: string;
  circular_number: string | null;
  document_type: string;
  publication_date: string | null;
  effective_date: string | null;
  source_url: string | null;
  processing_status: ProcessingStatus;
  extraction_error: string | null;
  created_at: string;
  clause_count?: number;
}

export interface Obligation {
  id: number;
  clause_id: number;
  obligation_text: string;
  obligation_type: string;
  responsible_role: string;
  explicit_deadline: string | null;
  deadline_basis: string | null;
  confidence_score: number;
  extraction_status: string;
  citation_status: string;
  review_status: string;
  regulator?: string;
  clause_number?: string;
  document_title?: string;
}

export interface Finding {
  id: number;
  obligation_id: number;
  policy_id: number | null;
  control_id: number | null;
  gap_description: string;
  gap_type: string;
  mapping_status: MappingStatus;
  severity: Severity;
  confidence_score: number;
  rationale: string;
  review_status: ReviewStatus;
  citation_status: string;
  created_at: string;
  obligation_text?: string;
  policy_name?: string;
  control_name?: string;
  clause_number?: string;
  regulator?: string;
  due_date?: string | null;
}

export interface ActionItem {
  id: number;
  finding_id: number;
  task_description: string;
  assigned_owner_id: number | null;
  assigned_owner_name?: string | null;
  suggested_due_date: string | null;
  approved_due_date: string | null;
  priority: Severity;
  status: string;
  completion_evidence: string | null;
}

export interface AuditLog {
  id: number;
  user_id: number | null;
  user_name?: string | null;
  entity_type: string;
  entity_id: string;
  action: string;
  previous_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  reason: string | null;
  timestamp: string;
}
