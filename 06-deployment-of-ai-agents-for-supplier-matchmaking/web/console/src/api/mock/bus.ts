import type { RunEvent } from '@/types';
type L = (e: RunEvent) => void;
const listeners = new Set<L>();
export const mockBus = { on(l: L) { listeners.add(l); return () => { listeners.delete(l); }; }, emit(e: RunEvent) { listeners.forEach((l) => l(e)); } };
