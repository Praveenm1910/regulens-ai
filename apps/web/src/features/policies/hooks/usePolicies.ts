import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryKeys } from '@/lib/query';
import { getPolicy, listPolicies, uploadPolicy } from '../services/policies';

export const usePolicies = () => useQuery({ queryKey: queryKeys.policies, queryFn: listPolicies });

export const usePolicy = (id: number | null) =>
  useQuery({ queryKey: [...queryKeys.policies, id], queryFn: () => getPolicy(id as number), enabled: id != null });

export function useUploadPolicy() {
  const client = useQueryClient();
  const { notify } = useToast();
  return useMutation({
    mutationFn: (file: File) => uploadPolicy(file),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.policies });
      notify('Policy uploaded.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}
