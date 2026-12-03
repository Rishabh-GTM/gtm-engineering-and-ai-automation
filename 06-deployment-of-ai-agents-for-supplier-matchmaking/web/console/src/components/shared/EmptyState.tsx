import type { ReactNode } from 'react';
export function EmptyState({ icon, title, body, action }: { icon?: ReactNode; title: string; body?: string; action?: ReactNode }) {
  return <div className="flex flex-col items-center justify-center gap-2 rounded-[var(--radius-card)] border border-dashed border-border bg-surface p-10 text-center">
    {icon && <div className="mb-1 grid size-12 place-items-center rounded-full bg-primary-tint text-primary-deep">{icon}</div>}
    <h3 className="text-base text-text">{title}</h3>{body && <p className="max-w-md text-sm text-muted">{body}</p>}{action}</div>;
}
export function Skeleton({ className = 'h-4 w-full' }: { className?: string }) { return <div className={`animate-pulse rounded-lg bg-primary-tint ${className}`} />; }
export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return <div role="alert" className="rounded-[var(--radius-card)] border border-red-200 bg-red-50 p-6 text-sm text-red-700">
    <p className="font-medium">Something went wrong</p><p className="mt-1">{message}</p>
    {onRetry && <button onClick={onRetry} className="mt-3 rounded-[var(--radius-control)] border border-red-200 bg-surface px-3 py-1.5 font-medium">Try again</button>}</div>;
}
