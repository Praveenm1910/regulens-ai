import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useToast } from '@/components/feedback/toast';
import { queryKeys } from '@/lib/query';
import { getControl, importControls, listControls } from '../services/controls';

export const useControls = () => useQuery({ queryKey: queryKeys.controls, queryFn: listControls });

export const useControl = (id: number | null) =>
  useQuery({ queryKey: [...queryKeys.controls, id], queryFn: () => getControl(id as number), enabled: id != null });

export function useImportControls() {
  const client = useQueryClient();
  const { notify } = useToast();
  return useMutation({
    mutationFn: (file: File) => importControls(file),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.controls });
      notify('Controls imported.', 'success');
    },
    onError: (error: Error) => notify(error.message, 'error'),
  });
}
