import { Bot, ListChecks, Radar, Search, type LucideIcon } from 'lucide-react';
const ICONS: Record<string, LucideIcon> = { Search, ListChecks, Radar };
export function AgentAvatar({ icon, size = 40 }: { icon: string; size?: number }) {
  const I = ICONS[icon] ?? Bot;
  return <span className="grid shrink-0 place-items-center rounded-full bg-primary-tint-2 text-primary-deep" style={{ width: size, height: size }} aria-hidden><I size={size * 0.5} /></span>;
}
