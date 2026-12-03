// Simulates Grok Bot workflow execution and emits the exact SSE event names from the contract.
import type { Approval, Artifact, Run, RunEventName, Step } from '@/types';
import { mockBus } from './bus';
import { MISSIONS } from './seed';
import { audit, db, id, nowIso, save } from './store';

const timers = new Map<string, ReturnType<typeof setTimeout>[]>();
const later = (runId: string, ms: number, fn: () => void) => { const h = setTimeout(fn, ms); timers.set(runId, [...(timers.get(runId) ?? []), h]); };
const rand = (a: number, b: number) => a + Math.random() * (b - a);
export const stop = (runId: string) => { timers.get(runId)?.forEach(clearTimeout); timers.delete(runId); };

function emit(run: Run, event: RunEventName, data: unknown) { run.updatedAt = nowIso(); save(); mockBus.emit({ event, runId: run.id, workspaceId: run.workspaceId, data }); }
function setStatus(run: Run, status: Run['status']) { run.status = status; emit(run, 'run.status', { status }); }
function log(run: Run, step: Step, message: string, level: 'info' | 'warn' | 'error' = 'info') { const line = { at: nowIso(), level, message }; step.logs.push(line); emit(run, 'log.appended', { stepId: step.id, line }); }
function stepUpdate(run: Run, step: Step, status: Step['status']) {
  step.status = status; if (status === 'running') step.startedAt = nowIso(); if (['done', 'failed', 'skipped'].includes(status)) step.endedAt = nowIso();
  emit(run, 'step.updated', { step });
}
const mission = (run: Run) => MISSIONS.find((m) => m.id === run.missionId)!;

function targetsFor(run: Run) {
  const m = mission(run);
  if (m.agentId === 'listings') return ['SaaS Hub', 'Agent Directory', 'Product Index', 'AI Tools List'].map((n, i) => ({ id: `t${i + 1}`, label: `${n} (example.com/${n.toLowerCase().replace(/\W+/g, '-')})`, selected: true }));
  if (m.id === 'seo_guest_posts') return ['Marketing Blog', 'Industry Weekly', 'Local News'].map((n, i) => ({ id: `t${i + 1}`, label: `${n} (example.com)`, selected: true }));
  if (m.agentId === 'market') return [{ id: 't1', label: 'All selected sources', selected: true }];
  return ['Local directory', 'City guide', 'Health finder'].map((n, i) => ({ id: `t${i + 1}`, label: `${n} (example.com)`, selected: true }));
}

export function startPlanning(run: Run) {
  setStatus(run, 'planning');
  run.steps = [{ id: id('st'), title: 'Draft the plan', status: 'running', startedAt: nowIso(), logs: [] }];
  emit(run, 'step.updated', { step: run.steps[0] });
  later(run.id, 1200, () => log(run, run.steps[0], 'Reading business profile and brief'));
  later(run.id, 3000, () => {
    const m = mission(run);
    const targets = targetsFor(run);
    run.plan = { summary: `${m.name} for ${String(run.inputs.productName ?? run.inputs.businessName ?? 'your business')}: ${targets.length} target(s).`, estimatedCredits: m.estimatedCredits,
      steps: [{ title: 'Research targets', detail: 'Check requirements and fit for each target' }, { title: 'Draft outputs', detail: 'One tailored draft per target' }, { title: 'Quality check', detail: 'Brand voice and guardrails' }], targets };
    stepUpdate(run, run.steps[0], 'done');
    if (run.guardrails.approvalMode === 'plan_and_external') {
      setStatus(run, 'awaiting_plan_approval');
      const a: Approval = { id: id('apr'), workspaceId: run.workspaceId, runId: run.id, kind: 'plan', reason: 'Your approval mode requires approving the plan first.', status: 'pending', requestedAt: nowIso() };
      db.approvals.push(a); emit(run, 'approval.requested', { approval: a });
    } else execute(run, targets.map((t) => t.id));
  });
}

export function execute(run: Run, selected: string[]) {
  if (!run.plan) return;
  run.plan.targets.forEach((t) => (t.selected = selected.includes(t.id)));
  const steps: Step[] = run.plan.steps.map((s) => ({ id: id('st'), title: s.title, status: 'pending', logs: [] }));
  run.steps = [...run.steps.filter((s) => s.status === 'done'), ...steps];
  setStatus(run, 'running');
  const willFail = Math.random() < 0.1; const failAt = Math.floor(Math.random() * steps.length);
  let t = 0;
  steps.forEach((step, i) => {
    t += rand(2000, 4000);
    later(run.id, t - 1800, () => { stepUpdate(run, step, 'running'); log(run, step, `Started: ${step.title}`); });
    later(run.id, t - 900, () => log(run, step, `Working on ${selected.length} target(s)`));
    later(run.id, t, () => {
      if (willFail && i === failAt) {
        log(run, step, 'Target site timed out', 'error'); stepUpdate(run, step, 'failed');
        steps.slice(i + 1).forEach((s) => stepUpdate(run, s, 'skipped'));
        run.error = 'Target site timed out'; run.status = 'failed'; emit(run, 'run.failed', { error: run.error }); emit(run, 'run.status', { status: 'failed' }); stop(run.id);
        return;
      }
      run.creditsUsed += Math.round((run.plan!.estimatedCredits / steps.length));
      stepUpdate(run, step, 'done');
      if (i === steps.length - 1) produceOutputs(run, selected);
    });
  });
}

function produceOutputs(run: Run, selected: string[]) {
  const m = mission(run);
  const type = m.outputTypes[0];
  const targets = run.plan!.targets.filter((t) => selected.includes(t.id));
  const external = m.requiresApproval && ['listing_draft', 'outreach_email'].includes(type);
  const list = external ? targets : [targets[0]];
  list.forEach((t) => {
    const art: Artifact = { id: id('art'), runId: run.id, type, title: `${m.name}: ${t.label}`, destination: external ? t.label : undefined,
      content: `## ${m.name}\n\n**Target:** ${t.label}\n\n${String(run.inputs.pitch ?? 'Your AI workforce, on one platform.')}\n`, status: external ? 'pending_approval' : 'published' };
    run.artifacts.push(art); emit(run, 'artifact.created', { artifact: art });
    if (external) {
      const a: Approval = { id: id('apr'), workspaceId: run.workspaceId, runId: run.id, artifactId: art.id, kind: type === 'outreach_email' ? 'send' : 'publish', destination: t.label, reason: 'This touches the outside world.', status: 'pending', requestedAt: nowIso() };
      db.approvals.push(a); emit(run, 'approval.requested', { approval: a });
    }
  });
  if (m.agentId === 'market') {
    const h = { id: id('h'), fromAgentId: 'market', toAgentId: 'listings', missionId: 'listings_create', reason: 'Found a new directory: example.com/new-directory', prefilledInputs: {} };
    run.handoffs.push(h); emit(run, 'handoff.suggested', { handoff: h });
  }
  if (external) setStatus(run, 'awaiting_output_approval'); else complete(run);
}

export function onOutputDecided(run: Run) {
  const pending = db.approvals.some((a) => a.runId === run.id && a.status === 'pending');
  if (pending || run.status !== 'awaiting_output_approval') return;
  setStatus(run, 'publishing');
  later(run.id, 2000, () => {
    run.artifacts.filter((a) => a.status === 'approved').forEach((a) => { a.status = 'published'; a.liveUrl = `https://example.com/listing/${a.id}`; audit(run.workspaceId, 'Grok Bot', 'artifact.published', a.title, { liveUrl: a.liveUrl }); });
    complete(run);
  });
}
function complete(run: Run) { run.status = 'completed'; emit(run, 'run.status', { status: 'completed' }); emit(run, 'run.completed', {}); audit(run.workspaceId, 'Grok Bot', 'run.completed', mission(run).name); stop(run.id); }

export function resumeAll() {
  db.runs.filter((r) => r.status === 'planning').forEach(startPlanning);
  db.runs.filter((r) => r.status === 'running' && r.plan).forEach((r) => execute(r, r.plan!.targets.filter((t) => t.selected).map((t) => t.id)));
  db.runs.filter((r) => r.status === 'publishing').forEach((r) => { r.status = 'awaiting_output_approval'; onOutputDecided(r); });
}
