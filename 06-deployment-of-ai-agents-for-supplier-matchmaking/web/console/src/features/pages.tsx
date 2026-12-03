// Phase 1 route stubs: each proves the shell + API client + mock wiring. Full screens arrive in Phases 2–4.
import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/endpoints';
import { useCurrentWorkspace, usePendingApprovals } from '@/app/hooks';
import { AgentAvatar } from '@/components/shared/AgentAvatar';
import { EmptyState, ErrorState, Skeleton } from '@/components/shared/EmptyState';
import { StatusChip } from '@/components/shared/StatusChip';
import { Logo } from '@/components/shared/Logo';
import { fmtNumber, fmtRelative } from '@/lib/format';
import { CheckSquare } from 'lucide-react';
import { Card, PagePlaceholder } from './Placeholder';

const Rows = () => <div className="flex flex-col gap-3"><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /></div>;

export function HomePage() {
  const ws = useCurrentWorkspace(); const { data: pending } = usePendingApprovals(ws?.id);
  const runs = useQuery({ queryKey: ['runs', ws?.id], queryFn: () => api.runs({ workspaceId: ws!.id }), enabled: !!ws });
  const live = runs.data?.items.filter((r) => ['planning', 'running', 'publishing'].includes(r.status)).length ?? 0;
  const published = runs.data?.items.flatMap((r) => r.artifacts).filter((a) => a.status === 'published').length ?? 0;
  return <PagePlaceholder title="Home" phase={2}>
    <section className="rounded-[var(--radius-card)] bg-primary-deep p-8 text-surface"><Logo variant="dark" className="h-7" />
      <h2 className="mt-4 text-2xl">Welcome back. Your AI workforce is on it.</h2><p className="mt-1 text-sm text-primary-tint-2">You approve, they act. Stay in control of everything that goes live.</p></section>
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {[['Approvals waiting', pending?.length ?? 0], ['Live runs', live], ['Published this month', published], ['Credits used', ws ? `${fmtNumber(ws.creditsUsed)} / ${fmtNumber(ws.creditCap)}` : '–']].map(([l, v]) =>
        <Card key={l as string} className="!p-5"><p className="text-sm text-muted">{l}</p><p className="tabular mt-2 font-display text-3xl font-bold text-text">{v}</p></Card>)}
    </div></PagePlaceholder>;
}

export function AgentsPage() {
  const ws = useCurrentWorkspace(); const q = useQuery({ queryKey: ['agents', ws?.id], queryFn: () => api.agents(ws!.id), enabled: !!ws });
  return <PagePlaceholder title="Agents" phase={2}><Card>
    {q.isLoading ? <Rows /> : q.isError ? <ErrorState message={(q.error as Error).message} onRetry={() => q.refetch()} /> :
      <ul className="divide-y divide-border">{q.data!.map((a) => <li key={a.id} className="flex items-center gap-4 py-3"><AgentAvatar icon={a.icon} />
        <div className="flex-1"><p className="font-medium">{a.name}</p><p className="text-sm text-muted">{a.description}</p></div>
        <span className="text-xs text-muted">{a.missions.length} missions</span><StatusChip status={a.status === 'paused' ? 'paused' : a.status === 'active' ? 'running' : 'draft'} /></li>)}</ul>}
  </Card></PagePlaceholder>;
}

export function MissionsPage() {
  const ws = useCurrentWorkspace(); const q = useQuery({ queryKey: ['runs', ws?.id], queryFn: () => api.runs({ workspaceId: ws!.id }), enabled: !!ws });
  return <PagePlaceholder title="Missions" phase={3}><Card>
    {q.isLoading ? <Rows /> : q.isError ? <ErrorState message={(q.error as Error).message} /> : !q.data!.items.length ? <EmptyState title="No missions yet" body="Start a mission from the Agents page." /> :
      <table className="w-full text-left text-sm"><thead className="text-muted"><tr><th className="py-2 font-medium">Mission</th><th className="font-medium">Status</th><th className="font-medium">Started</th><th className="text-right font-medium">Credits</th></tr></thead>
        <tbody>{q.data!.items.map((r) => <tr key={r.id} className="border-t border-border"><td className="py-3">{r.missionId}</td><td><StatusChip status={r.status} /></td><td className="text-muted">{fmtRelative(r.createdAt)} · {r.startedBy}</td><td className="tabular text-right">{r.creditsUsed}</td></tr>)}</tbody></table>}
  </Card></PagePlaceholder>;
}

export function ApprovalsPage() {
  const ws = useCurrentWorkspace(); const { data, isLoading } = usePendingApprovals(ws?.id);
  return <PagePlaceholder title="Approvals" phase={3}><Card>
    {isLoading ? <Rows /> : !data?.length ? <EmptyState icon={<CheckSquare size={20} />} title="Nothing waiting on you. Your agents are working." /> :
      <ul className="divide-y divide-border">{data.map((a) => <li key={a.id} className="flex items-center justify-between py-3"><span><span className="font-medium capitalize">{a.kind}</span> <span className="text-muted">· {a.destination ?? a.runId}</span></span><span className="text-xs text-muted">{fmtRelative(a.requestedAt)}</span></li>)}</ul>}
  </Card></PagePlaceholder>;
}

export const ResultsPage = () => <PagePlaceholder title="Results" phase={4}><EmptyState title="Results arrive in Phase 4" body="Outcomes per agent, rendered from generic result blocks." /></PagePlaceholder>;
export const SchedulesPage = () => <PagePlaceholder title="Schedules" phase={4}><EmptyState title="Schedules arrive in Phase 4" body="Recurring missions in plain language, with pause, resume and run now." /></PagePlaceholder>;
export const SettingsPage = () => <PagePlaceholder title="Settings" phase={4}><EmptyState title="Settings arrive in Phase 4" body="Business profile, team, guardrails, integrations, audit log and backend connection." /></PagePlaceholder>;
export const NotFound = () => <EmptyState title="Page not found" body="That page doesn't exist." />;
