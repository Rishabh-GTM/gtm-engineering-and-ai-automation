export type ApiMode = 'mock' | 'live';
export const ENV_MODE: ApiMode = (import.meta.env.VITE_API_MODE as ApiMode) === 'live' ? 'live' : 'mock';
export const ENV_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? '';
