// Live updates. Mock: in-memory bus. Live: native EventSource, falls back to 5s polling if SSE fails.
import { clientConfig, sseUrl } from './client';
import { mockBus } from './mock/bus';
import type { RunEvent, RunEventName } from '@/types';

export const EVENT_NAMES: RunEventName[] = ['run.status', 'step.updated', 'log.appended', 'artifact.created', 'approval.requested', 'handoff.suggested', 'run.completed', 'run.failed'];

export function subscribe(path: string, filter: (e: RunEvent) => boolean, onEvent: (e: RunEvent) => void, onPoll?: () => void): () => void {
  if (clientConfig.mode === 'mock') return mockBus.on((e) => { if (filter(e)) onEvent(e); });
  let poll: ReturnType<typeof setInterval> | undefined;
  const es = new EventSource(sseUrl(path));
  EVENT_NAMES.forEach((name) => es.addEventListener(name, (m) => {
    try { const parsed = JSON.parse((m as MessageEvent).data); onEvent({ event: name, ...parsed }); } catch { /* ignore malformed */ }
  }));
  es.onerror = () => { es.close(); if (!poll && onPoll) poll = setInterval(onPoll, 5000); };
  return () => { es.close(); if (poll) clearInterval(poll); };
}
export const subscribeWorkspace = (wsId: string, cb: (e: RunEvent) => void, onPoll?: () => void) => subscribe(`/workspaces/${wsId}/events`, (e) => e.workspaceId === wsId, cb, onPoll);
export const subscribeRun = (runId: string, cb: (e: RunEvent) => void, onPoll?: () => void) => subscribe(`/runs/${runId}/events`, (e) => e.runId === runId, cb, onPoll);
