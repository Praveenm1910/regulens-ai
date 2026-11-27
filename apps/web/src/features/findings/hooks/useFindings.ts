import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryKeys } from '@/lib/query';
import { getFinding, listFindings, patchFinding, type FindingFilters, type FindingPatch } from '../services/findings';

export const useFindings = (filters: FindingFilters) =>
  useQuery({ queryKey: queryKeys.findings({ ...filters }), queryFn: () => listFindings(filters) });

export const useFinding = (id: number | null, enabled = true) =>
  useQuery({
    queryKey: queryKeys.finding(id ?? 0),
    queryFn: () => getFinding(id as number),
    enabled: id != null && enabled,
  });

export function usePatchFinding() {
  const client = useQueryClient();
  const { notify } = useToast();
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: FindingPatch }) => patchFinding(id, payload),
    onSuccess: (_data, variables) => {
      void client.invalidateQueries({ queryKey: ['findings'] });
      void client.invalidateQueries({ queryKey: ['dashboard'] });
      void client.invalidateQueries({ queryKey: queryKeys.finding(variables.id) });
      notify('Finding updated and recorded in the audit log.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}
