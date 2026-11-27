import { apiFetch } from '@/lib/api';
import type { FindingDetail, ReviewHistory } from '@/types/api';

export interface ReviewPayload {
  comments?: string;
  reason?: string;
  severity?: string;
  owner_id?: number;
  due_date?: string;
  gap_description?: string;
  policy_id?: number | null;
  control_id?: number | null;
}

function submit(action: string, findingId: number, payload: ReviewPayload) {
  return apiFetch<FindingDetail>(`/reviews/${findingId}/${action}`, { method: 'POST', body: payload });
}

export const approveFinding = (findingId: number, payload: ReviewPayload) => submit('approve', findingId, payload);
export const rejectFinding = (findingId: number, payload: ReviewPayload) => submit('reject', findingId, payload);
export const editFinding = (findingId: number, payload: ReviewPayload) => submit('edit', findingId, payload);
export const requestReanalysis = (findingId: number, payload: ReviewPayload) =>
  submit('request-reanalysis', findingId, payload);
export const getReviewHistory = (findingId: number) => apiFetch<ReviewHistory[]>(`/reviews/${findingId}/history`);
