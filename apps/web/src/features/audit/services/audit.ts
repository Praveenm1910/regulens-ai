import { apiFetch } from '@/lib/api';
import { queryString } from '@/lib/utils';
import type { AuditLog, Paginated } from '@/types/api';

export interface AuditFilters {
  page: number;
  page_size: number;
  search?: string;
  entity_type?: string;
  action?: string;
  user_id?: number | string;
  date_from?: string;
  date_to?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export const listAuditLogs = (filters: AuditFilters) =>
  apiFetch<Paginated<AuditLog>>(`/audit-logs${queryString({ ...filters })}`);

export const getAuditLog = (id: number) => apiFetch<AuditLog>(`/audit-logs/${id}`);
