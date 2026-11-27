import { useQuery } from '@tanstack/react-query';
import { queryKeys } from '@/lib/query';
import { getAuditLog, listAuditLogs, type AuditFilters } from '../services/audit';

export const useAuditLogs = (filters: AuditFilters) =>
  useQuery({ queryKey: queryKeys.auditLogs({ ...filters }), queryFn: () => listAuditLogs(filters) });

export const useAuditLog = (id: number | null) =>
  useQuery({ queryKey: ['audit-logs', id], queryFn: () => getAuditLog(id as number), enabled: id != null });
