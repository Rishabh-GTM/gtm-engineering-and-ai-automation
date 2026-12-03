import type { RunStatus, StepStatus } from '@/types';
import { cx } from '@/lib/format';
type S = RunStatus | StepStatus | 'paused';
const MAP: Record<string, { label: string; cls: string; pulse?: boolean }> = {
  draft: { label: 'Draft', cls: 'bg-slate-50 text-slate-700' }, planning: { label: 'Planning', cls: 'bg-sky-50 text-sky-700' },
  awaiting_plan_approval: { label: 'Needs approval', cls: 'bg-amber-50 text-amber-700' }, awaiting_output_approval: { label: 'Needs approval', cls: 'bg-amber-50 text-amber-700' },
  waiting_approval: { label: 'Needs approval', cls: 'bg-amber-50 text-amber-700' }, running: { label: 'Running', cls: 'bg-violet-50 text-violet-700', pulse: true },
  publishing: { label: 'Publishing', cls: 'bg-violet-50 text-violet-700', pulse: true }, completed: { label: 'Completed', cls: 'bg-green-50 text-green-700' },
  done: { label: 'Done', cls: 'bg-green-50 text-green-700' }, failed: { label: 'Failed', cls: 'bg-red-50 text-red-700' },
  cancelled: { label: 'Cancelled', cls: 'bg-slate-50 text-slate-700' }, paused: { label: 'Paused', cls: 'bg-slate-50 text-slate-700' },
  pending: { label: 'Pending', cls: 'bg-slate-50 text-slate-700' }, skipped: { label: 'Skipped', cls: 'bg-slate-50 text-slate-700' },
};
export function StatusChip({ status }: { status: S }) {
  const s = MAP[status] ?? MAP.draft;
  return <span className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium', s.cls)}>
    {s.pulse && <span className="size-1.5 rounded-full bg-current animate-pulse" aria-hidden />}{s.label}</span>;
}
