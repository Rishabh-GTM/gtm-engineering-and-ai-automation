export function Logo({ variant = 'light' }: { variant?: 'light' | 'dark'; className?: string }) {
  return <span className={`font-display text-lg font-bold ${variant === 'dark' ? 'text-surface' : 'text-text'}`}>Agent Console</span>;
}
