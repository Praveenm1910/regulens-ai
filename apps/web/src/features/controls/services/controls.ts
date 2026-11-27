import { apiFetch } from '@/lib/api';
import type { Control } from '@/types/api';

export interface ControlImportResult {
  [key: string]: unknown;
}

export const listControls = () => apiFetch<Control[]>('/controls');
export const getControl = (id: number) => apiFetch<Control>(`/controls/${id}`);

export function importControls(file: File) {
  const formData = new FormData();
  formData.append('file', file);
  return apiFetch<ControlImportResult>('/controls/import', { method: 'POST', body: formData });
}
