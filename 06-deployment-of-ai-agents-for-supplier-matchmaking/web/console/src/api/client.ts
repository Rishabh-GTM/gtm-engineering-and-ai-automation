// Every network call in the app goes through this file.
import { ENV_BASE_URL, ENV_MODE, type ApiMode } from './config';
import { mockFetch } from './mock';
import type { ApiErrorBody } from '@/types';

export class ApiError extends Error { constructor(public status: number, public code: string, message: string) { super(message); } }

let mode: ApiMode = ENV_MODE;
let baseUrl = ENV_BASE_URL;
let token: string | null = null;
export const clientConfig = {
  get mode() { return mode; }, get baseUrl() { return baseUrl; },
  set(next: { mode?: ApiMode; baseUrl?: string; token?: string | null }) {
    if (next.mode) mode = next.mode; if (next.baseUrl !== undefined) baseUrl = next.baseUrl; if (next.token !== undefined) token = next.token;
  },
};

export async function request<T>(method: string, path: string, body?: unknown, query?: Record<string, string | undefined>): Promise<T> {
  const qs = query ? Object.entries(query).filter(([, v]) => v !== undefined && v !== '').map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v!)}`).join('&') : '';
  const full = qs ? `${path}?${qs}` : path;
  if (mode === 'mock') {
    const res = await mockFetch(method, full, body);
    if (res.status >= 400) { const e = res.body as ApiErrorBody; throw new ApiError(res.status, e.error.code, e.error.message); }
    return res.body as T;
  }
  const res = await fetch(`${baseUrl.replace(/\/$/, '')}${full}`, {
    method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const json = res.status === 204 ? undefined : await res.json().catch(() => undefined);
  if (!res.ok) { const e = (json as ApiErrorBody | undefined)?.error; throw new ApiError(res.status, e?.code ?? 'http_error', e?.message ?? res.statusText); }
  return json as T;
}

export function sseUrl(path: string) { return `${baseUrl.replace(/\/$/, '')}${path}${token ? `${path.includes('?') ? '&' : '?'}token=${encodeURIComponent(token)}` : ''}`; }
