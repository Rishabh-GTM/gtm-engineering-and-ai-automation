import { useEffect, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { Bell, Bot, CalendarClock, CheckSquare, ChevronsLeft, ChevronsRight, Command, Home, LineChart, ListTodo, Menu, Settings, X } from 'lucide-react';
import { Logo } from '@/components/shared/Logo';
import { cx } from '@/lib/format';
import { can } from '@/lib/rbac';
import type { Role } from '@/types';
import { useCurrentWorkspace, useHealth, useMe, usePendingApprovals, useWorkspaceEvents, useWorkspaces } from './hooks';
import { useSession } from './session';

const NAV = [
  { to: '/', label: 'Home', icon: Home, end: true }, { to: '/agents', label: 'Agents', icon: Bot }, { to: '/missions', label: 'Missions', icon: ListTodo },
  { to: '/approvals', label: 'Approvals', icon: CheckSquare, badge: true }, { to: '/results', label: 'Results', icon: LineChart },
  { to: '/schedules', label: 'Schedules', icon: CalendarClock }, { to: '/settings', label: 'Settings', icon: Settings },
];

function WorkspaceSwitcher({ collapsed }: { collapsed: boolean }) {
  const { data: workspaces } = useWorkspaces(); const ws = useCurrentWorkspace(); const role = useSession((s) => s.role); const setWorkspace = useSession((s) => s.setWorkspace);
  if (!ws || collapsed) return null;
  if (!can.switchWorkspace(role)) return <div className="px-3 py-2 text-sm font-medium text-text">{ws.name}</div>;
  return <label className="block px-3"><span className="sr-only">Workspace</span>
    <select value={ws.id} onChange={(e) => setWorkspace(e.target.value)} className="w-full rounded-[var(--radius-control)] border border-border bg-surface px-3 py-2 text-sm font-medium text-text">
      {workspaces?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select></label>;
}

function Sidebar({ collapsed, onToggle, onNavigate }: { collapsed: boolean; onToggle?: () => void; onNavigate?: () => void }) {
  const ws = useCurrentWorkspace(); const { data: pending } = usePendingApprovals(ws?.id);
  return <nav aria-label="Main" className={cx('flex h-full flex-col gap-4 border-r border-border bg-surface py-4 transition-[width] duration-200', collapsed ? 'w-[72px]' : 'w-64')}>
    <div className="flex items-center justify-between px-4">{collapsed ? <span className="font-display text-lg font-bold text-primary">AI</span> : <Logo />}
      {onToggle && <button onClick={onToggle} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} className="rounded-lg p-1 text-muted hover:bg-primary-tint">{collapsed ? <ChevronsRight size={18} /> : <ChevronsLeft size={18} />}</button>}</div>
    <WorkspaceSwitcher collapsed={collapsed} />
    <ul className="flex flex-col gap-1 px-2">{NAV.map(({ to, label, icon: I, end, badge }) => <li key={to}>
      <NavLink to={to} end={end} onClick={onNavigate} title={collapsed ? label : undefined} className={({ isActive }) => cx('flex items-center gap-3 rounded-[var(--radius-control)] px-3 py-2 text-sm font-medium transition-colors duration-150', isActive ? 'bg-primary-tint text-primary-deep' : 'text-muted hover:bg-primary-tint hover:text-text')}>
        <I size={18} aria-hidden />{!collapsed && <span className="flex-1">{label}</span>}
        {badge && !!pending?.length && <span aria-label={`${pending.length} waiting`} className="tabular rounded-full bg-primary px-2 text-xs font-semibold text-surface">{pending.length}</span>}
      </NavLink></li>)}</ul>
  </nav>;
}

function StatusPill() {
  const mode = useSession((s) => s.apiMode); const { data, isError } = useHealth();
  const degraded = isError || (data && data.status !== 'ok');
  const label = degraded ? 'Degraded' : mode === 'mock' ? 'Mock' : 'Live';
  const cls = degraded ? 'bg-amber-50 text-amber-700' : mode === 'mock' ? 'bg-primary-tint text-primary-deep' : 'bg-green-50 text-green-700';
  return <span role="status" className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold', cls)}><span className="size-1.5 rounded-full bg-current" aria-hidden />{label}</span>;
}

function UserMenu() {
  const { data: me } = useMe(); const role = useSession((s) => s.role); const setRole = useSession((s) => s.setRole); const mode = useSession((s) => s.apiMode);
  const [open, setOpen] = useState(false);
  return <div className="relative">
    <button onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open} className="flex items-center gap-2 rounded-full border border-border bg-surface py-1 pl-1 pr-3 text-sm font-medium">
      <span className="grid size-7 place-items-center rounded-full bg-primary text-xs font-bold text-surface">{me?.user.name[0] ?? '?'}</span>
      <span className="hidden sm:inline">{me?.user.name}</span><span className="hidden text-xs capitalize text-muted sm:inline">· {role}</span></button>
    {open && <div role="menu" className="absolute right-0 z-30 mt-2 w-56 rounded-[var(--radius-card)] border border-border bg-surface p-2 shadow-[var(--shadow-soft)]">
      <p className="px-2 py-1 text-xs text-muted">{me?.user.email}</p>
      {mode === 'mock' && <><p className="mt-2 px-2 text-xs font-semibold uppercase tracking-wide text-muted">Test as role</p>
        {(['admin', 'approver', 'viewer'] as Role[]).map((r) => <button key={r} role="menuitemradio" aria-checked={role === r} onClick={() => { setRole(r); setOpen(false); }}
          className={cx('block w-full rounded-lg px-2 py-1.5 text-left text-sm capitalize', role === r ? 'bg-primary-tint text-primary-deep' : 'hover:bg-primary-tint')}>{r}</button>)}</>}
    </div>}</div>;
}

export function Layout() {
  const [collapsed, setCollapsed] = useState(false); const [drawer, setDrawer] = useState(false);
  const ws = useCurrentWorkspace(); const { data: me } = useMe(); const { workspaceId, role, setWorkspace, setRole } = useSession();
  useWorkspaceEvents(ws?.id);
  useEffect(() => { if (ws && !workspaceId) setWorkspace(ws.id); }, [ws, workspaceId, setWorkspace]);
  useEffect(() => { if (me && !role) setRole(me.memberships.find((m) => m.workspaceId === ws?.id)?.role ?? 'viewer'); }, [me, role, ws, setRole]);
  return <div className="flex h-full">
    <div className="hidden md:block"><Sidebar collapsed={collapsed} onToggle={() => setCollapsed((c) => !c)} /></div>
    {drawer && <div className="fixed inset-0 z-40 md:hidden"><div className="absolute inset-0 bg-text/40" onClick={() => setDrawer(false)} />
      <div className="relative h-full w-64"><Sidebar collapsed={false} onNavigate={() => setDrawer(false)} />
        <button onClick={() => setDrawer(false)} aria-label="Close menu" className="absolute right-2 top-4 p-1 text-muted"><X size={18} /></button></div></div>}
    <div className="flex min-w-0 flex-1 flex-col">
      <header className="flex h-16 items-center gap-3 border-b border-border bg-surface/80 px-4 backdrop-blur md:px-6">
        <button className="md:hidden" onClick={() => setDrawer(true)} aria-label="Open menu"><Menu size={20} /></button>
        <button className="flex flex-1 items-center gap-2 rounded-[var(--radius-control)] border border-border bg-bg px-3 py-2 text-left text-sm text-muted sm:max-w-sm" aria-label="Open command palette">
          <Command size={14} aria-hidden /> <span className="flex-1">Search or jump to…</span><kbd className="hidden rounded border border-border px-1.5 text-xs sm:inline">⌘K</kbd></button>
        <div className="ml-auto flex items-center gap-3"><StatusPill />
          <button aria-label="Notifications" className="rounded-full p-2 text-muted hover:bg-primary-tint"><Bell size={18} /></button><UserMenu /></div>
      </header>
      <main className="min-w-0 flex-1 overflow-y-auto p-4 md:p-8"><Outlet /></main>
    </div></div>;
}
