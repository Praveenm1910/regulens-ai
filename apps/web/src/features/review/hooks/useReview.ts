import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryKeys } from '@/lib/query';
import type { FindingFilters } from '@/features/findings/services/findings';
import { listFindings } from '@/features/findings/services/findings';
import {
  approveFinding,
  editFinding,
  getReviewHistory,
  rejectFinding,
  requestReanalysis,
  type ReviewPayload,
} from '../services/review';

export const usePendingFindings = (filters: FindingFilters) =>
  useQuery({
    queryKey: [...queryKeys.findings({ ...filters }), 'review-queue'],
    queryFn: () => listFindings({ ...filters, review_status: 'PENDING' }),
  });

export const useReviewHistory = (id: number | null) =>
  useQuery({
    queryKey: ['reviews', id, 'history'],
    queryFn: () => getReviewHistory(id as number),
    enabled: id != null,
  });

function useReviewMutation(action: string, fn: (id: number, payload: ReviewPayload) => Promise<unknown>) {
  const client = useQueryClient();
  const { notify } = useToast();
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: ReviewPayload }) => fn(id, payload),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['findings'] });
      void client.invalidateQueries({ queryKey: ['reviews'] });
      void client.invalidateQueries({ queryKey: ['audit-logs'] });
      void client.invalidateQueries({ queryKey: ['dashboard'] });
      void client.invalidateQueries({ queryKey: ['action-plans'] });
      notify(`${action} recorded successfully.`, 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}

export const useApproveFinding = () => useReviewMutation('Approval', approveFinding);
export const useRejectFinding = () => useReviewMutation('Rejection', rejectFinding);
export const useEditFinding = () => useReviewMutation('Edit', editFinding);
export const useRequestReanalysis = () => useReviewMutation('Reanalysis request', requestReanalysis);
