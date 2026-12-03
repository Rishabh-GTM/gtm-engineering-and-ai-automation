import type { Role } from '@/types';
export const can = {
  approve: (r: Role | null) => r === 'admin' || r === 'approver',
  launch: (r: Role | null) => r === 'admin' || r === 'approver',
  switchWorkspace: (r: Role | null) => r === 'admin',
  manageAgents: (r: Role | null) => r === 'admin',
  manageBackend: (r: Role | null) => r === 'admin',
};
export const VIEWER_TOOLTIP = 'Viewers can see everything but cannot approve.';
