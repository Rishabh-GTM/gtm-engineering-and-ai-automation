import { createBrowserRouter } from 'react-router-dom';
import { Layout } from './Layout';
import { AgentsPage, ApprovalsPage, HomePage, MissionsPage, NotFound, ResultsPage, SchedulesPage, SettingsPage } from '@/features/pages';
import { PagePlaceholder } from '@/features/Placeholder';
const Stub = ({ t, p }: { t: string; p: number }) => <PagePlaceholder title={t} phase={p} />;
export const router = createBrowserRouter([{ path: '/', element: <Layout />, children: [
  { index: true, element: <HomePage /> },
  { path: 'agents', element: <AgentsPage /> }, { path: 'agents/:agentId', element: <Stub t="Agent" p={2} /> },
  { path: 'missions', element: <MissionsPage /> }, { path: 'missions/new', element: <Stub t="New mission" p={2} /> }, { path: 'missions/:runId', element: <Stub t="Run detail" p={3} /> },
  { path: 'approvals', element: <ApprovalsPage /> }, { path: 'approvals/:approvalId', element: <ApprovalsPage /> },
  { path: 'results', element: <ResultsPage /> }, { path: 'schedules', element: <SchedulesPage /> },
  { path: 'settings', element: <SettingsPage /> }, { path: 'settings/:section', element: <SettingsPage /> },
  { path: '*', element: <NotFound /> },
] }]);
