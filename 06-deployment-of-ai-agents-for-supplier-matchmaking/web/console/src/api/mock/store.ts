// In-memory mock DB persisted to localStorage.
import type { Agent, Approval, AuditEvent, LearningItem, Me, Run, Schedule, Workspace } from '@/types';
import * as seed from './seed';

export interface DB { me: Me; workspaces: Workspace[]; hired: Record<string, Record<string, Agent['status']>>; runs: Run[]; approvals: Approval[]; schedules: Schedule[]; learning: LearningItem[]; audit: AuditEvent[]; }
const KEY = 'aih-console-mock-v1';

function fresh(): DB {
  return { me: seed.seedMe, workspaces: seed.seedWorkspaces(), hired: structuredClone(seed.seedHired), runs: seed.seedRuns(), approvals: seed.seedApprovals(), schedules: seed.seedSchedules(), learning: seed.seedLearning(), audit: seed.seedAudit() };
}
function load(): DB {
  try { const raw = localStorage.getItem(KEY); if (raw) return JSON.parse(raw) as DB; } catch { /* ignore */ }
  return fresh();
}
export let db: DB = load();
let t: ReturnType<typeof setTimeout> | undefined;
export function save() { clearTimeout(t); t = setTimeout(() => { try { localStorage.setItem(KEY, JSON.stringify(db)); } catch { /* quota */ } }, 50); }
export function reset() { db = fresh(); save(); }
export const id = (p: string) => `${p}_${Math.random().toString(36).slice(2, 10)}`;
export const nowIso = () => new Date().toISOString();
export function audit(workspaceId: string, actor: string, action: string, target: string, meta?: Record<string, unknown>) {
  db.audit.unshift({ id: id('au'), workspaceId, actor, action, target, at: nowIso(), meta }); save();
}
