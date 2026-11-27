import { api, apiFetch } from '@/lib/api';
import type {
  ChangePasswordRequest,
  MessageResponse,
  Notification,
  ProfileUpdate,
  User,
} from '@/types/api';

export function getMyProfile(): Promise<User> {
  return api.me();
}

export function updateMyProfile(payload: ProfileUpdate): Promise<User> {
  return apiFetch<User>('/profile/me', { method: 'PATCH', body: payload });
}

export function changePassword(payload: ChangePasswordRequest): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/profile/change-password', { method: 'POST', body: payload });
}

export function getNotifications(limit = 50): Promise<Notification[]> {
  return apiFetch<Notification[]>(`/notifications?limit=${limit}`);
}

export { markNotificationRead } from './settings';
