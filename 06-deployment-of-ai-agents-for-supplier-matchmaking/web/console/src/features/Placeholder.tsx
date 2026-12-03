import type { ReactNode } from 'react';
import { Hammer } from 'lucide-react';
export function PagePlaceholder({ title, phase, children }: { title: string; phase: number; children?: ReactNode }) {
  return <div className="mx-auto flex max-w-6xl flex-col gap-6">
    <div className="flex items-center justify-between gap-4"><h1 className="text-2xl text-text">{title}</h1>
      <span className="inline-flex items-center gap-1.5 rounded-full bg-primary-tint px-3 py-1 text-xs font-medium text-primary-deep"><Hammer size={12} aria-hidden />Full screen in Phase {phase}</span></div>
    {children}</div>;
}
export const Card = ({ children, className = '' }: { children: ReactNode; className?: string }) =>
  <section className={`rounded-[var(--radius-card)] border border-border bg-surface p-6 shadow-[var(--shadow-soft)] ${className}`}>{children}</section>;
