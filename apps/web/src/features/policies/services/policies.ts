import { apiFetch } from '@/lib/api';
import type { Policy } from '@/types/api';

export const listPolicies = () => apiFetch<Policy[]>('/policies');
export const getPolicy = (id: number) => apiFetch<Policy>(`/policies/${id}`);

export function uploadPolicy(file: File) {
  const formData = new FormData();
  formData.append('file', file);
  return apiFetch<Policy>('/policies/upload', { method: 'POST', body: formData });
}
