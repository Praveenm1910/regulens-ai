import { apiFetch } from '@/lib/api';
import { queryString } from '@/lib/utils';
import type { Finding, FindingDetail, Paginated } from '@/types/api';

export interface FindingFilters {
  page: number;
  page_size: number;
  search?: string;
  severity?: string;
  review_status?: string;
  citation_status?: string;
  regulator?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export const listFindings = (filters: FindingFilters) =>
  apiFetch<Paginated<Finding>>(`/findings${queryString({ ...filters })}`);

export const getFinding = (id: number) => apiFetch<FindingDetail>(`/findings/${id}`);

export interface FindingPatch {
  severity?: string;
  gap_description?: string;
  rationale?: string;
  policy_id?: number | null;
  control_id?: number | null;
  review_status?: string;
  due_date?: string;
  reason?: string;
}

export const patchFinding = (id: number, payload: FindingPatch) =>
  apiFetch<FindingDetail>(`/findings/${id}`, { method: 'PATCH', body: payload });

export const analyzeFindings = (payload: { document_id: number; obligation_ids?: number[]; create_actions?: boolean }) =>
  apiFetch<WorkflowResult>('/findings/analyze', { method: 'POST', body: payload });

interface WorkflowResult {
  [key: string]: unknown;
}

export { listFindings as searchFindings };
