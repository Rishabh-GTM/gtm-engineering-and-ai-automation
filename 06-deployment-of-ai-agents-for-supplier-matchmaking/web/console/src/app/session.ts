import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { clientConfig } from '@/api/client';
import type { ApiMode } from '@/api/config';
import type { Role } from '@/types';

interface Session { workspaceId: string | null; role: Role | null; apiMode: ApiMode; baseUrl: string;
  setWorkspace: (id: string) => void; setRole: (r: Role) => void; setApi: (mode: ApiMode, baseUrl?: string) => void; }
export const useSession = create<Session>()(persist((set) => ({
  workspaceId: null, role: null, apiMode: clientConfig.mode, baseUrl: clientConfig.baseUrl,
  setWorkspace: (workspaceId) => set({ workspaceId }),
  setRole: (role) => set({ role }),
  setApi: (apiMode, baseUrl) => { clientConfig.set({ mode: apiMode, baseUrl }); set({ apiMode, ...(baseUrl !== undefined ? { baseUrl } : {}) }); },
}), { name: 'aih-console-session', onRehydrateStorage: () => (s) => { if (s) clientConfig.set({ mode: s.apiMode, baseUrl: s.baseUrl }); } }));
