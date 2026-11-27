import { apiFetch } from '@/lib/api';
import { queryString } from '@/lib/utils';
import type { Citation, Obligation, Paginated } from '@/types/api';

export interface ObligationFilters {
  page: number;
  page_size: number;
  search?: string;
  regulator?: string;
  obligation_type?: string;
  review_status?: string;
}

export const listObligations = (filters: ObligationFilters) =>
  apiFetch<Paginated<Obligation>>(`/obligations${queryString({ ...filters })}`);

export const getObligation = (id: number) => apiFetch<Obligation>(`/obligations/${id}`);
export const getCitation = (id: number) => apiFetch<Citation>(`/obligations/${id}/citations`);
