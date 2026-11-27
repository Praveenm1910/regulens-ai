export const TOKEN_KEY = 'regulens_token';
export const UNAUTHORIZED_EVENT = 'regulens:unauthorized';

function resolveApiBaseUrl(): string {
  let base = (typeof import.meta !== 'undefined' ? import.meta.env.VITE_API_BASE_URL : undefined)?.trim();
  if (!base) {
    return '/api/v1';
  }
  base = base.replace(/\/+$/, '');
  // If host provided without protocol (e.g. from Render property: host)
  if (!base.startsWith('http://') && !base.startsWith('https://') && !base.startsWith('/')) {
    base = `https://${base}`;
  }
  // Ensure /api/v1 suffix if not already pointing to an api path
  if (!base.endsWith('/api/v1') && !base.endsWith('/api')) {
    base = `${base}/api/v1`;
  }
  return base;
}

export const API_BASE_URL = resolveApiBaseUrl();

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly body?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(TOKEN_KEY);
}

export interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: BodyInit | object | null;
  auth?: boolean;
}

function extractMessage(body: unknown, fallback: string): string {
  const record = body as { detail?: unknown; message?: unknown } | null;
  if (record && typeof record === 'object') {
    if (typeof record.detail === 'string') return record.detail;
    if (Array.isArray(record.detail)) {
      return record.detail
        .map((item) => {
          const entry = item as { msg?: unknown; loc?: unknown[] };
          return `${Array.isArray(entry.loc) ? entry.loc.join('.') + ': ' : ''}${String(entry.msg ?? item)}`;
        })
        .join('; ');
    }
    if (typeof record.message === 'string') return record.message;
  }
  return fallback;
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, auth = true, headers, ...rest } = options;
  const requestHeaders = new Headers(headers);
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
  let payload: BodyInit | undefined;

  if (body == null) {
    payload = undefined;
  } else if (isFormData || typeof body === 'string' || body instanceof Blob || body instanceof URLSearchParams) {
    payload = body as BodyInit;
  } else {
    requestHeaders.set('Content-Type', 'application/json');
    payload = JSON.stringify(body);
  }

  const token = getToken();
  if (auth && token) requestHeaders.set('Authorization', `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...rest, headers: requestHeaders, body: payload });
  } catch (error) {
    const rawMsg = error instanceof Error ? error.message : 'Network request failed';
    const isNetwork = rawMsg.toLowerCase().includes('fetch') || rawMsg.toLowerCase().includes('network');
    const userMsg = isNetwork
      ? `Cannot connect to server at ${API_BASE_URL}. If deploying to cloud (such as Render), the backend may take 30–60s to boot. Please wait a moment and retry.`
      : rawMsg;
    throw new ApiError(0, userMsg);
  }

  const text = await response.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text) as unknown;
    } catch {
      parsed = text;
    }
  }

  if (!response.ok) {
    if (response.status === 401 && auth) {
      clearToken();
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT));
      }
    }
    throw new ApiError(response.status, extractMessage(parsed, `Request failed (${response.status})`), parsed);
  }

  return parsed as T;
}

export const api = {
  login: (email: string, password: string) =>
    apiFetch<import('../types/api').LoginResponse>('/auth/login', {
      method: 'POST',
      body: { email, password },
      auth: false,
    }),
  me: () => apiFetch<import('../types/api').User>('/auth/me'),
  health: () => apiFetch<import('../types/api').HealthResponse>('/health', { auth: false }),
  checkConnection: async (): Promise<boolean> => {
    try {
      const base = API_BASE_URL.replace(/\/api\/v1\/?$/, '');
      const healthUrl = base ? `${base}/healthz` : '/healthz';
      const res = await fetch(healthUrl, { method: 'GET' });
      return res.ok;
    } catch {
      return false;
    }
  },
};
