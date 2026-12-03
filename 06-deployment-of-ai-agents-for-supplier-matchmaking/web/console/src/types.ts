export type Role = 'admin' | 'approver' | 'viewer';
export type MissionGroup = 'get_found' | 'win_trust' | 'run_ops';
export type RunStatus = 'draft' | 'planning' | 'awaiting_plan_approval' | 'running' | 'awaiting_output_approval' | 'publishing' | 'completed' | 'failed' | 'cancelled';
export type StepStatus = 'pending' | 'running' | 'waiting_approval' | 'done' | 'failed' | 'skipped';
export type ApprovalMode = 'plan_and_external' | 'external_only';

export interface BusinessProfile { name: string; website: string; industry: string; locations: string[]; services: string[]; competitors: string[]; targetKeywords: string[]; brandVoice: string; }
export interface Guardrails { approvalMode: ApprovalMode; creditCap: number; allowedDestinations: string[]; blockedDestinations?: string[]; }
export interface Workspace { id: string; name: string; industry: string; website: string; timezone: string; profile: BusinessProfile; guardrails: Guardrails; creditCap: number; creditsUsed: number; isDemo: boolean; }
export type JsonSchema = { type?: string; title?: string; description?: string; format?: string; enum?: string[]; items?: JsonSchema; properties?: Record<string, JsonSchema>; required?: string[]; default?: unknown; 'x-widget'?: 'textarea' | 'tags' | 'multiselect' | 'file'; 'x-profile'?: keyof BusinessProfile; };
export interface Mission { id: string; agentId: string; name: string; description: string; inputSchema: JsonSchema; outputTypes: Artifact['type'][]; requiresApproval: boolean; estimatedCredits: number; defaultCadence?: Schedule['cadence']; }
export interface Agent { id: string; name: string; group: MissionGroup; description: string; icon: string; status: 'active' | 'paused' | 'not_hired'; missions: Mission[]; }
export interface Plan { summary: string; steps: { title: string; detail: string }[]; targets: { id: string; label: string; selected: boolean }[]; estimatedCredits: number; }
export interface LogLine { at: string; level: 'info' | 'warn' | 'error'; message: string; }
export interface Step { id: string; title: string; status: StepStatus; startedAt?: string; endedAt?: string; logs: LogLine[]; }
export interface Artifact { id: string; runId: string; type: 'listing_draft' | 'outreach_email' | 'content_brief' | 'report' | 'digest' | 'dataset'; title: string; destination?: string; content: string; data?: unknown; status: 'draft' | 'pending_approval' | 'approved' | 'rejected' | 'published'; liveUrl?: string; }
export interface Handoff { id: string; fromAgentId: string; toAgentId: string; missionId: string; reason: string; prefilledInputs: Record<string, unknown>; }
export interface Run { id: string; workspaceId: string; agentId: string; missionId: string; status: RunStatus; inputs: Record<string, unknown>; guardrails: Guardrails; plan?: Plan; steps: Step[]; artifacts: Artifact[]; handoffs: Handoff[]; creditsUsed: number; startedBy: string; createdAt: string; updatedAt: string; error?: string; }
export interface Approval { id: string; workspaceId: string; runId: string; artifactId?: string; kind: 'plan' | 'publish' | 'send' | 'post'; destination?: string; reason: string; status: 'pending' | 'approved' | 'rejected' | 'changes_requested'; requestedAt: string; decidedBy?: string; decidedAt?: string; note?: string; }
export interface Schedule { id: string; workspaceId: string; agentId: string; missionId: string; inputs: Record<string, unknown>; cadence: { type: 'daily' | 'weekly' | 'monthly'; days?: number[]; time: string; timezone: string }; paused: boolean; nextRunAt: string; lastRunId?: string; }
export interface ResultBlock { type: 'kpi' | 'timeseries' | 'table' | 'list' | 'markdown'; title: string; data: unknown; }
export interface LearningItem { id: string; agentId: string; title: string; summary: string; source?: string; learnedAt: string; }
export interface AuditEvent { id: string; workspaceId: string; actor: string; action: string; target: string; at: string; meta?: Record<string, unknown>; }
export interface User { id: string; name: string; email: string; }
export interface Membership { workspaceId: string; role: Role; }
export interface Me { user: User; memberships: Membership[]; }
export interface Health { status: 'ok' | 'degraded' | 'down'; mode: 'mock' | 'live'; version: string; }
export interface Page<T> { items: T[]; nextCursor?: string | null; }
export interface ApiErrorBody { error: { code: string; message: string } }

export type RunEventName = 'run.status' | 'step.updated' | 'log.appended' | 'artifact.created' | 'approval.requested' | 'handoff.suggested' | 'run.completed' | 'run.failed';
export interface RunEvent { event: RunEventName; runId: string; workspaceId: string; data: unknown; }
