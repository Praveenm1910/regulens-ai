import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryKeys } from '@/lib/query';
import {
  generateActionPlans,
  getActionPlan,
  listActionPlans,
  patchActionPlan,
  type ActionPlanFilters,
  type ActionPlanPatch,
} from '../services/actionPlans';

export const useActionPlans = (filters: ActionPlanFilters) =>
  useQuery({ queryKey: queryKeys.actionPlans({ ...filters }), queryFn: () => listActionPlans(filters) });

export const useActionPlan = (id: number | null) =>
  useQuery({ queryKey: queryKeys.actionPlan(id ?? 0), queryFn: () => getActionPlan(id as number), enabled: id != null });

function useRefresh() {
  const client = useQueryClient();
  return () => {
    void client.invalidateQueries({ queryKey: ['action-plans'] });
    void client.invalidateQueries({ queryKey: ['dashboard'] });
    void client.invalidateQueries({ queryKey: ['findings'] });
  };
}

export function usePatchActionPlan() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: ActionPlanPatch }) => patchActionPlan(id, payload),
    onSuccess: () => {
      refresh();
      notify('Action plan updated.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}

export function useGenerateActionPlans() {
  const refresh = useRefresh();
  const { notify } = useToast();
  return useMutation({
    mutationFn: (payload: { finding_ids?: number[]; document_id?: number }) => generateActionPlans(payload),
    onSuccess: () => {
      refresh();
      notify('Action plan drafts generated.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}
