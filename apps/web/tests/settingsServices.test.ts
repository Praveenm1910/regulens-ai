import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { setToken } from '@/lib/api';
import {
  getAdminSettings,
  getSettingHistory,
  resetSetting,
  updateSetting,
  validateSetting,
} from '@/features/settings/services/settings';
import {
  changePassword,
  getNotifications,
  updateMyProfile,
} from '@/features/settings/services/profile';

const fetchMock = vi.fn();

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('settings and profile services', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock);
    fetchMock.mockReset();
    setToken('test-jwt');
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('loads admin settings from the admin API', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ sections: [], generated_at: new Date().toISOString() }));
    await getAdminSettings();
    expect(fetchMock.mock.calls[0][0]).toContain('/api/v1/admin/settings');
  });

  it('sends updates, validation and resets with encoded keys', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse({ section: 'general', key: 'application_name', value: 'Test' })));
    await updateSetting('general', 'application_name', { value: 'Test', reason: 'automated test' });
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain('/admin/settings/general/application_name');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(String(init.body))).toEqual({ value: 'Test', reason: 'automated test' });

    await validateSetting('sources', 'max_upload_mb', 500);
    expect(fetchMock.mock.calls[1][0]).toContain('/admin/settings/validate?section=sources&key=max_upload_mb');

    await resetSetting('general', 'application_name', 'restore');
    const [resetUrl, resetInit] = fetchMock.mock.calls[2] as [string, RequestInit];
    expect(resetUrl).toContain('/reset');
    expect(JSON.parse(String(resetInit.body))).toEqual({ reason: 'restore' });
  });

  it('filters configuration history and loads notification events', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([])).mockResolvedValueOnce(jsonResponse([]));
    await getSettingHistory({ section: 'general', limit: 10 });
    expect(fetchMock.mock.calls[0][0]).toContain('/admin/settings/history?section=general&limit=10');
    await getNotifications(10);
    expect(fetchMock.mock.calls[1][0]).toContain('/notifications?limit=10');
  });

  it('submits profile and password changes to separate secure workflows', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse({ message: 'ok' })));
    await updateMyProfile({ name: 'Test User', email: 'test@example.com' });
    const [profileUrl, profileInit] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(profileUrl).toContain('/profile/me');
    expect(profileInit.method).toBe('PATCH');

    await changePassword({ current_password: 'old', new_password: 'new-password' });
    const [passwordUrl, passwordInit] = fetchMock.mock.calls[1] as [string, RequestInit];
    expect(passwordUrl).toContain('/profile/change-password');
    expect(JSON.parse(String(passwordInit.body))).toEqual({
      current_password: 'old',
      new_password: 'new-password',
    });
  });
});
