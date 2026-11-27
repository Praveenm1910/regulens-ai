import { useQuery } from '@tanstack/react-query';
import { queryKeys } from '@/lib/query';
import { getCitation, getObligation, listObligations, type ObligationFilters } from '../services/obligations';

export const useObligations = (filters: ObligationFilters) =>
  useQuery({ queryKey: queryKeys.obligations({ ...filters }), queryFn: () => listObligations(filters) });

export const useObligationCitation = (id: number | null) =>
  useQuery({ queryKey: ['obligations', id, 'citations'], queryFn: () => getCitation(id as number), enabled: id != null });

export const useObligation = (id: number | null) =>
  useQuery({ queryKey: ['obligations', id], queryFn: () => getObligation(id as number), enabled: id != null });
