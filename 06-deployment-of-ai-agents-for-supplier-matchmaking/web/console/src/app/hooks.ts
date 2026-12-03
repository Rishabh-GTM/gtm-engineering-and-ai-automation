import { useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/api/endpoints';
import { subscribeWorkspace } from '@/api/sse';
import { useSession } from './session';

export const useMe = () => useQuery({ queryKey: ['me'], queryFn: api.me });
export const useWorkspaces = () => useQuery({ queryKey: ['workspaces'], queryFn: api.workspaces });
export const useHealth = () => useQuery({ queryKey: ['health'], queryFn: api.health, refetchInterval: 30000, retry: 0 });
export function useCurrentWorkspace() {
  const id = useSession((s) => s.workspaceId); const { data } = useWorkspaces();
  return data?.find((w) => w.id === id) ?? data?.[0];
}
export function usePendingApprovals(wsId?: string) {
  return useQuery({ queryKey: ['approvals', wsId, 'pending'], queryFn: () => api.approvals({ workspaceId: wsId!, status: 'pending' }), enabled: !!wsId });
}
/** Workspace SSE: keeps badges, tiles and lists fresh. */
export function useWorkspaceEvents(wsId?: string) {
  const qc = useQueryClient();
  useEffect(() => {
    if (!wsId) return;
    const refresh = () => { qc.invalidateQueries({ queryKey: ['approvals', wsId] }); qc.invalidateQueries({ queryKey: ['runs', wsId] }); };
    return subscribeWorkspace(wsId, (e) => {
      qc.invalidateQueries({ queryKey: ['run', e.runId] });
      if (e.event !== 'log.appended') refresh();
    }, refresh);
  }, [wsId, qc]);
}
