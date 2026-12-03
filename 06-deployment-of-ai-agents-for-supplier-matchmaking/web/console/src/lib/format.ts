export const fmtNumber = (n: number) => new Intl.NumberFormat('en-IN').format(n);
export function fmtRelative(iso: string) {
  const d = (Date.now() - new Date(iso).getTime()) / 1000;
  if (d < 60) return 'just now'; if (d < 3600) return `${Math.floor(d / 60)}m ago`; if (d < 86400) return `${Math.floor(d / 3600)}h ago`; return `${Math.floor(d / 86400)}d ago`;
}
export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ');
