export type Role = 'ADMIN' | 'COMPLIANCE_OFFICER' | 'CONTROL_OWNER' | 'VIEWER';
export type ReviewStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'NEEDS_REANALYSIS' | 'EDITED';
export type CitationStatus = 'VERIFIED' | 'UNVERIFIED' | 'NOT_CHECKED' | 'FAILED';
export type Severity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type ActionStatus =
  | 'DRAFT'
  | 'PENDING_APPROVAL'
  | 'APPROVED'
  | 'IN_PROGRESS'
  | 'COMPLETED'
  | 'BLOCKED'
  | 'CANCELLED';
export type Priority = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export interface User {
  id: number;
  name: string;
  first_name: string | null;
  last_name: string | null;
  email: string;
  phone: string | null;
  job_title: string | null;
  role: Role;
  department: string | null;
  organization: string | null;
  avatar_url: string | null;
  timezone: string;
  preferred_language: string;
  is_active: boolean;
  created_at: string;
  updated_at?: string | null;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Clause {
  id: number;
  clause_number: string | null;
  page_number: number | null;
  clause_text: string;
  source_start_offset: number | null;
  source_end_offset: number | null;
}

export interface Regulation {
  id: number;
  regulator: string | null;
  document_title: string;
  circular_number: string | null;
  document_type: string | null;
  publication_date: string | null;
  effective_date: string | null;
  source_url: string | null;
  processing_status: string;
  extraction_error: string | null;
  created_at: string;
  clause_count: number;
  file_path?: string | null;
  raw_text?: string | null;
}

export interface WorkflowResult {
  [key: string]: unknown;
}

export interface Obligation {
  id: number;
  clause_id: number;
  obligation_text: string;
  obligation_type: string | null;
  responsible_role: string | null;
  explicit_deadline: string | null;
  deadline_basis: string | null;
  confidence_score: number;
  review_status: string;
  citation_status: string;
  clause_number: string | null;
  document_title: string | null;
  regulator: string | null;
}

export interface Citation {
  verified: boolean;
  document_id: number | null;
  clause_id: number | null;
  regulator: string | null;
  document_title: string | null;
  circular_number: string | null;
  clause_number: string | null;
  page_number: number | null;
  exact_source_text: string | null;
  source_url: string | null;
}

export interface Policy {
  id: number;
  policy_name: string;
  version: string | null;
  section_reference: string | null;
  owner: string | null;
  content: string | null;
  effective_date: string | null;
  review_date: string | null;
  status: string;
  created_at: string;
}

export interface Control {
  id: number;
  control_id: string | null;
  control_name: string;
  description: string | null;
  owner_name: string | null;
  implementation_status: string;
  evidence_reference: string | null;
  last_tested: string | null;
  created_at: string;
}

export interface Finding {
  id: number;
  obligation_id: number;
  policy_id: number | null;
  control_id: number | null;
  gap_description: string;
  gap_type: string | null;
  mapping_status: string;
  severity: string;
  confidence_score: number;
  rationale: string | null;
  review_status: string;
  citation_status: string;
  target_due_date: string | null;
  created_at: string;
  updated_at: string;
  obligation_text: string | null;
  clause_number: string | null;
  regulator: string | null;
  document_title: string | null;
  policy_name: string | null;
  control_name: string | null;
  due_date: string | null;
}

export interface FindingDetail extends Finding {
  citations: Citation[];
  reviews: ReviewHistory[];
  actions: ActionPlan[];
}

export interface ActionPlan {
  id: number;
  finding_id: number;
  title: string;
  task_description: string | null;
  assigned_owner_id: number | null;
  assigned_owner_name: string | null;
  suggested_due_date: string | null;
  approved_due_date: string | null;
  priority: string;
  required_evidence: string | null;
  source_clause_reference: string | null;
  status: string;
  completion_evidence: string | null;
  created_at: string;
  severity: string | null;
  finding_gap: string | null;
}

export interface ReviewHistory {
  id: number;
  finding_id: number;
  action: string;
  reviewer_id: number | null;
  reviewer_name: string | null;
  comments: string | null;
  reason: string | null;
  previous_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  created_at: string;
}

export interface AuditLog {
  id: number;
  user_id: number | null;
  user_name: string | null;
  entity_type: string;
  entity_id: string | null;
  action: string;
  previous_value: unknown;
  new_value: unknown;
  reason: string | null;
  timestamp: string;
}

export interface DashboardSummary {
  total_documents: number;
  total_obligations: number;
  open_findings: number;
  critical_findings: number;
  pending_approvals: number;
  overdue_action_items: number;
  covered_obligations?: number;
  partially_covered_obligations?: number;
  uncovered_obligations?: number;
  average_confidence?: number;
}

export interface NamedCount {
  label: string;
  count: number;
}

export interface RegulatorSummary {
  regulator: string;
  documents: number;
  obligations: number;
  findings: number;
}

export interface DeadlineItem {
  id: number;
  title: string;
  due_date: string;
  kind: string;
  severity: string | null;
  status: string;
}

export interface ActivityItem {
  id: number;
  action: string;
  entity_type: string;
  entity_id: string | number;
  user_name: string | null;
  reason: string | null;
  timestamp: string;
}

export interface ReviewQueueItem {
  id: number;
  obligation_text: string;
  severity: string;
  confidence_score: number;
  citation_status: string;
  created_at: string;
  regulator: string | null;
  gap_description: string | null;
}

export interface HealthResponse {
  status: string;
  app_env?: string;
  llm_provider?: string;
  demo_mode?: boolean;
  [key: string]: unknown;
}

export interface QaResponse {
  answer: string;
  citations: unknown;
  insufficient_evidence: boolean;
  disclaimer: string;
}

export type UnknownRecord = Record<string, unknown>;

export type SettingType =
  | 'string'
  | 'number'
  | 'integer'
  | 'boolean'
  | 'select'
  | 'textarea'
  | 'json'
  | 'list'
  | 'secret';

export interface SettingOption {
  label: string;
  value: string | number | boolean;
}

export interface SettingEntry {
  section: string;
  key: string;
  label: string;
  description: string;
  type: SettingType;
  value: unknown;
  default_value: unknown;
  options: SettingOption[];
  min?: number | null;
  max?: number | null;
  step?: number | null;
  pattern?: string | null;
  sensitive: boolean;
  masked: boolean;
  configured: boolean;
  requires_confirmation: boolean;
  resettable: boolean;
  version: number;
  updated_at: string | null;
  updated_by: string | null;
}

export interface SettingsSection {
  id: string;
  label: string;
  description: string;
  entries: SettingEntry[];
}

export interface AdminSettingsResponse {
  sections: SettingsSection[];
  generated_at: string;
}

export interface SettingHistoryEntry {
  id: number;
  section: string;
  key: string;
  version: number;
  old_value: unknown;
  new_value: unknown;
  changed_by: string | null;
  reason: string | null;
  created_at: string;
}

export interface SettingVersion {
  section: string;
  key: string;
  version: number;
  updated_at: string | null;
  updated_by: string | null;
}

export interface SettingValidationResponse {
  section: string;
  key: string;
  valid: boolean;
  message?: string | null;
  normalized_value?: unknown;
}

export interface SettingUpdatePayload {
  value: unknown;
  reason?: string | null;
}

export interface UserAccessUpdate {
  role?: Role | null;
  is_active?: boolean | null;
  reason?: string | null;
}

export interface Notification {
  id: number;
  event: string;
  channel: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface ProfileUpdate {
  name: string;
  first_name?: string | null;
  last_name?: string | null;
  email: string;
  phone?: string | null;
  job_title?: string | null;
  department?: string | null;
  organization?: string | null;
  avatar_url?: string | null;
  timezone?: string;
  preferred_language?: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface MessageResponse {
  message: string;
}
