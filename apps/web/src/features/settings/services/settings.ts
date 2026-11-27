import { apiFetch } from '@/lib/api';
import type {
  AdminSettingsResponse,
  MessageResponse,
  ProfileUpdate,
  SettingEntry,
  SettingHistoryEntry,
  SettingUpdatePayload,
  SettingValidationResponse,
  SettingVersion,
  User,
  UserAccessUpdate,
} from '@/types/api';

export { getHealth } from '@/features/dashboard/services/dashboard';

const segment = (value: string) => encodeURIComponent(value);

function queryString(params: Record<string, unknown>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value));
  });
  const encoded = search.toString();
  return encoded ? `?${encoded}` : '';
}

export function getAdminSettings(): Promise<AdminSettingsResponse> {
  return apiFetch<AdminSettingsResponse>('/admin/settings');
}

export function getSettingHistory(params: Record<string, unknown> = {}): Promise<SettingHistoryEntry[]> {
  return apiFetch<SettingHistoryEntry[]>(`/admin/settings/history${queryString(params)}`);
}

export function getSettingVersions(): Promise<SettingVersion[]> {
  return apiFetch<SettingVersion[]>('/admin/settings/versions');
}

export function validateSetting(
  section: string,
  key: string,
  value: unknown,
): Promise<SettingValidationResponse> {
  return apiFetch<SettingValidationResponse>(
    `/admin/settings/validate${queryString({ section, key })}`,
    { method: 'POST', body: { value } },
  );
}

export function updateSetting(
  section: string,
  key: string,
  payload: SettingUpdatePayload,
): Promise<SettingEntry> {
  return apiFetch<SettingEntry>(`/admin/settings/${segment(section)}/${segment(key)}`, {
    method: 'PUT',
    body: payload,
  });
}

export function resetSetting(
  section: string,
  key: string,
  reason?: string | null,
): Promise<SettingEntry> {
  return apiFetch<SettingEntry>(`/admin/settings/${segment(section)}/${segment(key)}/reset`, {
    method: 'POST',
    body: { reason: reason || undefined },
  });
}

export function listAdminUsers(): Promise<User[]> {
  return apiFetch<User[]>('/admin/users');
}

export function updateUserAccess(userId: number, payload: UserAccessUpdate): Promise<User> {
  return apiFetch<User>(`/admin/users/${userId}/access`, {
    method: 'PATCH',
    body: payload,
  });
}

export function adminUpdateUserProfile(userId: number, payload: ProfileUpdate): Promise<User> {
  return apiFetch<User>(`/admin/users/${userId}/profile`, {
    method: 'PUT',
    body: payload,
  });
}

export function markNotificationRead(notificationId: number): Promise<MessageResponse> {
  return apiFetch<MessageResponse>(`/notifications/${notificationId}/read`, { method: 'POST' });
}
