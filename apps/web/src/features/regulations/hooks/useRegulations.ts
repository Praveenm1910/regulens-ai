import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryClient as appQueryClient, queryKeys } from '@/lib/query';
import {
  addRegulationUrl,
  analyzeRegulation,
  extractObligations,
  getClauses,
  getRegulation,
  listRegulations,
  uploadRegulation,
  type RegulationFilters,
  type RegulationMetadata,
} from '../services/regulations';

export const useRegulations = (filters: RegulationFilters) =>
  useQuery({ queryKey: queryKeys.regulations({ ...filters }), queryFn: () => listRegulations(filters) });

export const useRegulation = (id: number | null) =>
  useQuery({
    queryKey: queryKeys.clauses(id ?? 0),
    queryFn: async () => ({ regulation: await getRegulation(id as number), clauses: await getClauses(id as number) }),
    enabled: id != null,
  });

export const useClauses = (id: number | null) =>
  useQuery({ queryKey: [...queryKeys.clauses(id ?? 0), 'list'], queryFn: () => getClauses(id as number), enabled: id != null });

function useRefresh() {
  const query = useQueryClient();
  return () => {
    void query.invalidateQueries({ queryKey: ['regulations'] });
    void query.invalidateQueries({ queryKey: ['obligations'] });
    void query.invalidateQueries({ queryKey: ['dashboard'] });
  };
}

export function useUploadRegulation() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: ({ file, metadata }: { file: File; metadata?: RegulationMetadata }) => uploadRegulation(file, metadata),
    onSuccess: () => {
      refresh();
      notify('Regulation uploaded. Processing has started.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}

export function useAddRegulationUrl() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: (payload: { url: string } & RegulationMetadata) => addRegulationUrl(payload),
    onSuccess: () => {
      refresh();
      notify('Regulation URL queued for processing.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}

export function useExtractObligations() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: (id: number) => extractObligations(id),
    onSuccess: () => {
      refresh();
      notify('Obligation extraction completed.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}

export function useAnalyzeRegulation() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload?: { obligation_ids?: number[]; create_actions?: boolean } }) =>
      analyzeRegulation(id, payload),
    onSuccess: () => {
      refresh();
      void appQueryClient.invalidateQueries({ queryKey: ['findings'] });
      notify('Analysis completed.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}
