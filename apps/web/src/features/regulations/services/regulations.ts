import { api, apiFetch } from '@/lib/api';
import { queryString } from '@/lib/utils';
import type { Clause, Paginated, Regulation, WorkflowResult } from '@/types/api';

export interface RegulationFilters {
  page: number;
  page_size: number;
  search?: string;
  regulator?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export const listRegulations = (filters: RegulationFilters) =>
  apiFetch<Paginated<Regulation>>(`/regulations${queryString({ ...filters })}`);

export const getRegulation = (id: number) => apiFetch<Regulation>(`/regulations/${id}`);
export const getClauses = (id: number) => apiFetch<Clause[]>(`/regulations/${id}/clauses`);

export interface RegulationMetadata {
  regulator?: string;
  document_title?: string;
  circular_number?: string;
  document_type?: string;
}

export function uploadRegulation(file: File, metadata: RegulationMetadata = {}) {
  const formData = new FormData();
  formData.append('file', file);
  Object.entries(metadata).forEach(([key, value]) => {
    if (value) formData.append(key, value);
  });
  return apiFetch<Regulation>('/regulations/upload', { method: 'POST', body: formData });
}

export function addRegulationUrl(payload: { url: string } & RegulationMetadata) {
  return apiFetch<Regulation>('/regulations/url', { method: 'POST', body: payload });
}

export const extractObligations = (id: number) =>
  apiFetch<WorkflowResult>(`/regulations/${id}/extract-obligations`, { method: 'POST' });

export const analyzeRegulation = (id: number, payload: { obligation_ids?: number[]; create_actions?: boolean } = {}) =>
  apiFetch<WorkflowResult>(`/regulations/${id}/analyze`, { method: 'POST', body: payload });

export const healthCheck = api.health;
