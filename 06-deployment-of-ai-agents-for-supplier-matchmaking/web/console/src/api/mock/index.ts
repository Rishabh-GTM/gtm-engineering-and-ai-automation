// Mock implementation of the Grok Bot API contract (section 7).
import type { Agent, Approval, Run, Schedule, Workspace } from '@/types';
import { agentsFor, MISSIONS } from './seed';
import { audit, db, id, nowIso, reset, save } from './store';
import { execute, onOutputDecided, resumeAll, startPlanning, stop } from './simulator';

type Res = { status: number; body: unknown };
const ok = (body: unknown, status = 200): Res => ({ status, body });
const err = (status: number, code: string, message: string): Res => ({ status, body: { error: { code, message } } });
const actor = () => db.me.user.name;
let resumed = false;

function page<T>(items: T[], cursor?: string | null, size = 25) { const start = cursor ? Number(cursor) : 0; const slice = items.slice(start, start + size); return { items: slice, nextCursor: start + size < items.length ? String(start + size) : null }; }
const findRun = (rid: string) => db.runs.find((r) => r.id === rid);

export async function mockFetch(method: string, url: string, body?: unknown): Promise<Res> {
  if (!resumed) { resumed = true; resumeAll(); }
  await new Promise((r) => setTimeout(r, 120 + Math.random() * 180));
  const [path, qs] = url.split('?'); const q = new URLSearchParams(qs ?? ''); const b = (body ?? {}) as Record<string, any>;
  const seg = path.split('/').filter(Boolean); const M = method.toUpperCase(); const is = (m: string, pat: string) => { if (m !== M) return false; const p = pat.split('/').filter(Boolean); return p.length === seg.length && p.every((x, i) => x.startsWith(':') || x === seg[i]); };
  try {
    if (is('GET', '/health')) return ok({ status: 'ok', mode: 'mock', version: 'mock-1' });
    if (is('POST', '/__mock/reset')) { db.runs.forEach((r) => stop(r.id)); reset(); return ok({ ok: true }); }
    if (is('GET', '/me')) return ok(db.me);
    if (is('GET', '/workspaces')) return ok(db.workspaces);
    if (is('GET', '/workspaces/:id')) { const w = db.workspaces.find((x) => x.id === seg[1]); return w ? ok(w) : err(404, 'not_found', 'Workspace not found'); }
    if (is('PATCH', '/workspaces/:id')) { const w = db.workspaces.find((x) => x.id === seg[1]); if (!w) return err(404, 'not_found', 'Workspace not found'); Object.assign(w, b as Partial<Workspace>); save(); audit(w.id, actor(), 'workspace.updated', w.name); return ok(w); }
    if (is('GET', '/workspaces/:id/agents')) return ok(agentsFor(db.hired[seg[1]] ?? {}));
    if (is('PATCH', '/workspaces/:id/agents/:agentId')) { (db.hired[seg[1]] ??= {})[seg[3]] = b.status as Agent['status']; save(); audit(seg[1], actor(), `agent.${b.status}`, seg[3]); return ok(agentsFor(db.hired[seg[1]]).find((a) => a.id === seg[3])); }
    if (is('POST', '/runs')) {
      const m = MISSIONS.find((x) => x.id === b.missionId); if (!m) return err(400, 'invalid_mission', 'Unknown mission');
      const run: Run = { id: id('run'), workspaceId: b.workspaceId, agentId: b.agentId, missionId: b.missionId, status: 'draft', inputs: b.inputs ?? {}, guardrails: b.guardrails, steps: [], artifacts: [], handoffs: [], creditsUsed: 0, startedBy: actor(), createdAt: nowIso(), updatedAt: nowIso() };
      db.runs.unshift(run); audit(run.workspaceId, actor(), 'run.started', m.name); startPlanning(run); return ok(run, 201);
    }
    if (is('GET', '/runs')) { let r = db.runs.filter((x) => x.workspaceId === q.get('workspaceId')); if (q.get('status')) r = r.filter((x) => x.status === q.get('status')); if (q.get('agentId')) r = r.filter((x) => x.agentId === q.get('agentId')); return ok(page(r, q.get('cursor'))); }
    if (is('GET', '/runs/:id')) { const r = findRun(seg[1]); return r ? ok(r) : err(404, 'not_found', 'Mission not found'); }
    if (seg[0] === 'runs' && M === 'POST') {
      const r = findRun(seg[1]); if (!r) return err(404, 'not_found', 'Mission not found');
      const planApproval = () => db.approvals.find((a) => a.runId === r.id && a.kind === 'plan' && a.status === 'pending');
      if (is('POST', '/runs/:id/plan/approve')) { if (r.status !== 'awaiting_plan_approval') return err(409, 'invalid_state', 'Plan is not awaiting approval'); const a = planApproval(); if (a) Object.assign(a, { status: 'approved', decidedBy: actor(), decidedAt: nowIso() }); audit(r.workspaceId, actor(), 'plan.approved', r.id, { selectedTargetIds: b.selectedTargetIds }); execute(r, b.selectedTargetIds ?? []); return ok(r); }
      if (is('POST', '/runs/:id/plan/reject')) { if (!b.reason) return err(400, 'reason_required', 'A reason is required'); const a = planApproval(); if (a) Object.assign(a, { status: 'rejected', decidedBy: actor(), decidedAt: nowIso(), note: b.reason }); r.status = 'cancelled'; r.error = `Plan rejected: ${b.reason}`; save(); audit(r.workspaceId, actor(), 'plan.rejected', r.id, { reason: b.reason }); return ok(r); }
      if (is('POST', '/runs/:id/cancel')) { stop(r.id); r.status = 'cancelled'; save(); audit(r.workspaceId, actor(), 'run.cancelled', r.id); return ok(r); }
      if (is('POST', '/runs/:id/retry')) { if (r.status !== 'failed') return err(409, 'invalid_state', 'Only failed missions can be retried'); r.error = undefined; r.artifacts = []; audit(r.workspaceId, actor(), 'run.retried', r.id); startPlanning(r); return ok(r); }
    }
    if (is('GET', '/approvals')) { let a = db.approvals.filter((x) => x.workspaceId === q.get('workspaceId')); if (q.get('status')) a = a.filter((x) => x.status === q.get('status')); return ok([...a].sort((x, y) => x.requestedAt.localeCompare(y.requestedAt))); }
    if (is('POST', '/approvals/:id/decision')) {
      const a = db.approvals.find((x) => x.id === seg[1]); if (!a) return err(404, 'not_found', 'Approval not found');
      if (a.kind === 'plan') return err(400, 'use_plan_endpoint', 'Use /runs/:id/plan/approve for plans');
      if (b.decision !== 'approve' && !b.note) return err(400, 'reason_required', 'A reason is required');
      const map = { approve: 'approved', reject: 'rejected', request_changes: 'changes_requested' } as const;
      Object.assign(a, { status: map[b.decision as keyof typeof map], decidedBy: actor(), decidedAt: nowIso(), note: b.note } as Partial<Approval>);
      const r = findRun(a.runId); const art = r?.artifacts.find((x) => x.id === a.artifactId);
      if (art) { if (b.editedContent) art.content = b.editedContent; art.status = b.decision === 'approve' ? 'approved' : 'rejected'; }
      save(); audit(a.workspaceId, actor(), `approval.${a.status}`, art?.title ?? a.id, b.note ? { note: b.note } : undefined);
      if (r) onOutputDecided(r); return ok(a);
    }
    if (is('GET', '/artifacts/:id')) { const art = db.runs.flatMap((r) => r.artifacts).find((x) => x.id === seg[1]); return art ? ok(art) : err(404, 'not_found', 'Artifact not found'); }
    if (is('GET', '/schedules')) return ok(db.schedules.filter((s) => s.workspaceId === q.get('workspaceId')));
    if (is('POST', '/schedules')) { const s: Schedule = { ...(b as Schedule), id: id('sch'), nextRunAt: new Date(Date.now() + 86400000).toISOString() }; db.schedules.push(s); save(); audit(s.workspaceId, actor(), 'schedule.created', s.missionId); return ok(s, 201); }
    if (is('PATCH', '/schedules/:id')) { const s = db.schedules.find((x) => x.id === seg[1]); if (!s) return err(404, 'not_found', 'Schedule not found'); Object.assign(s, b); save(); audit(s.workspaceId, actor(), 'schedule.updated', s.missionId); return ok(s); }
    if (is('DELETE', '/schedules/:id')) { db.schedules = db.schedules.filter((x) => x.id !== seg[1]); save(); return ok(undefined, 204); }
    if (is('POST', '/schedules/:id/run-now')) { const s = db.schedules.find((x) => x.id === seg[1]); if (!s) return err(404, 'not_found', 'Schedule not found'); const ws = db.workspaces.find((w) => w.id === s.workspaceId)!; return mockFetch('POST', '/runs', { workspaceId: s.workspaceId, agentId: s.agentId, missionId: s.missionId, inputs: s.inputs, guardrails: ws.guardrails }); }
    if (is('GET', '/results')) {
      const runs = db.runs.filter((r) => r.workspaceId === q.get('workspaceId') && (!q.get('agentId') || r.agentId === q.get('agentId')));
      const arts = runs.flatMap((r) => r.artifacts);
      return ok([
        { type: 'kpi', title: 'Published', data: { value: arts.filter((a) => a.status === 'published').length } },
        { type: 'kpi', title: 'Missions completed', data: { value: runs.filter((r) => r.status === 'completed').length } },
        { type: 'table', title: 'Live URLs', data: { columns: ['Output', 'Live URL'], rows: arts.filter((a) => a.liveUrl).map((a) => [a.title, a.liveUrl]) } },
      ]);
    }
    if (is('GET', '/learning-feed')) return ok(db.learning);
    if (is('GET', '/audit')) return ok(page(db.audit.filter((a) => a.workspaceId === q.get('workspaceId')), q.get('cursor')));
    return err(404, 'not_found', `No mock route for ${M} ${path}`);
  } catch (e) { return err(500, 'mock_error', (e as Error).message); }
}
