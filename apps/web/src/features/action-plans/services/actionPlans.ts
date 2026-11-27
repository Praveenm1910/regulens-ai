import { apiFetch } from '@/lib/api';
import { queryString } from '@/lib/utils';
import type { ActionPlan, Paginated } from '@/types/api';

export interface ActionPlanFilters {
  page: number;
  page_size: number;
  search?: string;
  status?: string;
  priority?: string;
  assigned_owner_id?: number | string;
  overdue?: boolean;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export const listActionPlans = (filters: ActionPlanFilters) =>
  apiFetch<Paginated<ActionPlan>>(`/action-plans${queryString({ ...filters })}`);

export const getActionPlan = (id: number) => apiFetch<ActionPlan>(`/action-plans/${id}`);

export interface ActionPlanPatch {
  status?: string;
  priority?: string;
  assigned_owner_id?: number | null;
  approved_due_date?: string;
  completion_evidence?: string;
  reason?: string;
}

export const patchActionPlan = (id: number, payload: ActionPlanPatch) =>
  apiFetch<ActionPlan>(`/action-plans/${id}`, { method: 'PATCH', body: payload });

export const generateActionPlans = (payload: { finding_ids?: number[]; document_id?: number }) =>
  apiFetch<unknown>('/action-plans/generate', { method: 'POST', body: payload });
