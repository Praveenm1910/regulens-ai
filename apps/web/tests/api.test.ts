import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { apiFetch, clearToken, getToken, setToken, TOKEN_KEY, UNAUTHORIZED_EVENT, ApiError } from '@/lib/api';
import { listPolicies } from '@/features/policies/services/policies';
import { listControls } from '@/features/controls/services/controls';

const fetchMock = vi.fn();

describe('api client', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock);
    fetchMock.mockReset();
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('adds the Bearer authorization header on authenticated requests', async () => {
    setToken('test-jwt');
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));

    const result = await apiFetch<{ ok: boolean }>('/dashboard/summary');

    expect(result).toEqual({ ok: true });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain('/api/v1/dashboard/summary');
    const headers = new Headers(init.headers);
    expect(headers.get('Authorization')).toBe('Bearer test-jwt');
  });

  it('omits the authorization header for unauthenticated requests', async () => {
    setToken('test-jwt');
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ status: 'healthy' }), { status: 200 }));

    await apiFetch('/health', { auth: false });

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(new Headers(init.headers).get('Authorization')).toBeNull();
  });

  it('throws ApiError with the backend detail on failure', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ detail: 'Invalid credentials' }), { status: 400 }));

    await expect(apiFetch('/auth/login', { method: 'POST', body: { email: 'a', password: 'b' }, auth: false })).rejects.toMatchObject({
      status: 400,
      message: 'Invalid credentials',
    });
    expect(ApiError).toBeDefined();
  });

  it('clears the token and emits an unauthorized event on 401', async () => {
    setToken('expired');
    const listener = vi.fn();
    window.addEventListener(UNAUTHORIZED_EVENT, listener);
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ detail: 'Unauthorized' }), { status: 401 }));

    await expect(apiFetch('/auth/me')).rejects.toMatchObject({ status: 401 });
    expect(getToken()).toBeNull();
    expect(window.localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener(UNAUTHORIZED_EVENT, listener);
  });

  it('does not send a content-type header for FormData', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ id: 1 }), { status: 200 }));
    const form = new FormData();
    form.append('file', new Blob(['test']), 'doc.txt');

    await apiFetch('/regulations/upload', { method: 'POST', body: form });

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(new Headers(init.headers).get('Content-Type')).toBeNull();
  });

  it('reads policies and controls as plain JSON arrays', async () => {
    fetchMock
      .mockResolvedValueOnce(new Response(JSON.stringify([{ id: 1, policy_name: 'Policy' }]), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify([{ id: 2, control_name: 'Control' }]), { status: 200 }));

    const policies = await listPolicies();
    const controls = await listControls();

    expect(policies).toEqual([{ id: 1, policy_name: 'Policy' }]);
    expect(controls).toEqual([{ id: 2, control_name: 'Control' }]);
  });

  it('clears tokens safely', () => {
    setToken('abc');
    clearToken();
    expect(getToken()).toBeNull();
  });
});
