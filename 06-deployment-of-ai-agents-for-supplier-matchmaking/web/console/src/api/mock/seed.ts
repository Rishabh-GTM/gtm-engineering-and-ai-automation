import type { Agent, Approval, AuditEvent, BusinessProfile, LearningItem, Me, Mission, Run, Schedule, Workspace } from '@/types';

const now = Date.now();
const iso = (offsetMin: number) => new Date(now + offsetMin * 60000).toISOString();

const profileField = (title: string, key: keyof BusinessProfile, extra: object = {}) => ({ type: 'string', title, 'x-profile': key, ...extra });

export const MISSIONS: Mission[] = [
  { id: 'seo_monthly_plan', agentId: 'seo', name: 'Monthly SEO + AI visibility plan', description: 'Prioritized actions and content briefs to rank in search and get cited by AI assistants.', requiresApproval: true, estimatedCredits: 40, outputTypes: ['content_brief', 'report'],
    inputSchema: { type: 'object', required: ['website'], properties: { website: profileField('Website', 'website', { format: 'uri' }), targetKeywords: { type: 'array', title: 'Target keywords', items: { type: 'string' }, 'x-widget': 'tags', 'x-profile': 'targetKeywords' }, locations: { type: 'array', title: 'Locations', items: { type: 'string' }, 'x-widget': 'tags', 'x-profile': 'locations' }, focus: { type: 'string', title: 'Focus', enum: ['Search rankings', 'AI assistant citations', 'Both'], default: 'Both' } } }, defaultCadence: { type: 'monthly', days: [1], time: '09:00', timezone: 'Asia/Kolkata' } },
  { id: 'seo_citations', agentId: 'seo', name: 'Citation builder', description: 'Find citation sources and prepare submissions. You approve before anything is submitted.', requiresApproval: true, estimatedCredits: 25, outputTypes: ['listing_draft'],
    inputSchema: { type: 'object', required: ['businessName'], properties: { businessName: profileField('Business name', 'name'), locations: { type: 'array', title: 'Locations', items: { type: 'string' }, 'x-widget': 'tags', 'x-profile': 'locations' }, maxSources: { type: 'number', title: 'Max sources', default: 10 } } } },
  { id: 'seo_guest_posts', agentId: 'seo', name: 'Guest post outreach', description: 'Free guest-post opportunities and drafted pitches. You approve before anything is sent.', requiresApproval: true, estimatedCredits: 30, outputTypes: ['outreach_email'],
    inputSchema: { type: 'object', properties: { topics: { type: 'array', title: 'Topics', items: { type: 'string' }, 'x-widget': 'tags' }, brandVoice: { type: 'string', title: 'Brand voice', 'x-widget': 'textarea', 'x-profile': 'brandVoice' }, freeOnly: { type: 'boolean', title: 'Free opportunities only', default: true } } } },
  { id: 'listings_create', agentId: 'listings', name: 'Create & publish listings', description: 'One tailored draft per SaaS/product directory. You approve, then it publishes and tracks the live URL.', requiresApproval: true, estimatedCredits: 35, outputTypes: ['listing_draft'],
    inputSchema: { type: 'object', required: ['productName', 'website'], properties: { productName: profileField('Product name', 'name'), website: profileField('Website', 'website', { format: 'uri' }), pitch: { type: 'string', title: 'One-line pitch', 'x-widget': 'textarea' }, categories: { type: 'array', title: 'Categories', items: { type: 'string', enum: ['AI agents', 'Marketing', 'SEO', 'Automation', 'Local business'] }, 'x-widget': 'multiselect' }, screenshots: { type: 'string', title: 'Screenshots', 'x-widget': 'file' } } } },
  { id: 'listings_refresh', agentId: 'listings', name: 'Refresh listings', description: 'Update existing listings with your latest positioning and features.', requiresApproval: true, estimatedCredits: 15, outputTypes: ['listing_draft'],
    inputSchema: { type: 'object', properties: { whatChanged: { type: 'string', title: "What's new", 'x-widget': 'textarea' } } } },
  { id: 'market_daily', agentId: 'market', name: 'Daily marketplace watch', description: 'New bots and agents added to marketplaces (incl. Claude-ecosystem marketplaces; free sources first), as lead cards.', requiresApproval: false, estimatedCredits: 10, outputTypes: ['digest'],
    inputSchema: { type: 'object', properties: { marketplaces: { type: 'array', title: 'Marketplaces', items: { type: 'string', enum: ['Claude ecosystem', 'GPT Store', 'Product Hunt', 'There\'s An AI For That'] }, 'x-widget': 'multiselect', default: ['Claude ecosystem', 'Product Hunt'] }, freeSourcesFirst: { type: 'boolean', title: 'Free sources first', default: true } } }, defaultCadence: { type: 'daily', time: '08:00', timezone: 'Asia/Kolkata' } },
  { id: 'market_competitors', agentId: 'market', name: 'Competitor watch', description: 'What changed at your competitors since the last check.', requiresApproval: false, estimatedCredits: 12, outputTypes: ['report'],
    inputSchema: { type: 'object', properties: { competitors: { type: 'array', title: 'Competitors', items: { type: 'string' }, 'x-widget': 'tags', 'x-profile': 'competitors', default: ['Vendasta', 'Thryv'] } } }, defaultCadence: { type: 'weekly', days: [2, 4], time: '09:00', timezone: 'Asia/Kolkata' } },
];

const AGENT_DEFS: Omit<Agent, 'status' | 'missions'>[] = [
  { id: 'seo', name: 'SEO & AI Visibility Agent', group: 'get_found', icon: 'Search', description: 'Gets you ranked in search and cited by AI assistants, with a clear monthly plan.' },
  { id: 'listings', name: 'Listings Agent', group: 'get_found', icon: 'ListChecks', description: 'Puts you on every directory that matters and keeps listings fresh.' },
  { id: 'market', name: 'Market Watch Agent', group: 'run_ops', icon: 'Radar', description: 'Spots new marketplace opportunities and competitor moves before you have to look.' },
];

export function agentsFor(hired: Record<string, Agent['status']>): Agent[] {
  return AGENT_DEFS.map((a) => ({ ...a, status: hired[a.id] ?? 'not_hired', missions: MISSIONS.filter((m) => m.agentId === a.id) }));
}

const defaultGuardrails = { approvalMode: 'plan_and_external' as const, creditCap: 100, allowedDestinations: [] as string[], blockedDestinations: [] as string[] };
export function seedWorkspaces(): Workspace[] {
  return [
    { id: 'ws_aih', name: 'Agent Console', industry: 'Software', website: 'https://example.com', timezone: 'Asia/Kolkata', isDemo: false, creditCap: 2000, creditsUsed: 412, guardrails: { ...defaultGuardrails, creditCap: 200 },
      profile: { name: 'Agent Console', website: 'https://example.com', industry: 'AI workforce platform', locations: ['India', 'Global'], services: ['AI agents', 'Listings', 'Market watch'], competitors: ['Vendasta', 'Thryv'], targetKeywords: ['ai workforce', 'ai agents for local business'], brandVoice: 'Plain, confident, outcome-first.' } },
    { id: 'ws_dental', name: 'Brightsmile Dental (Demo)', industry: 'Dental clinic', website: 'https://example.com/brightsmile', timezone: 'Asia/Kolkata', isDemo: true, creditCap: 500, creditsUsed: 120, guardrails: defaultGuardrails,
      profile: { name: 'Brightsmile Dental', website: 'https://example.com/brightsmile', industry: 'Dental clinic', locations: ['Pune'], services: ['Cleaning', 'Implants', 'Braces'], competitors: [], targetKeywords: ['dentist near me', 'dental implants pune'], brandVoice: 'Warm and reassuring.' } },
    { id: 'ws_auto', name: 'Torque Auto Repair (Demo)', industry: 'Auto repair', website: 'https://example.com/torque', timezone: 'Asia/Kolkata', isDemo: true, creditCap: 500, creditsUsed: 0, guardrails: defaultGuardrails,
      profile: { name: 'Torque Auto Repair', website: 'https://example.com/torque', industry: 'Auto repair', locations: [], services: [], competitors: [], targetKeywords: [], brandVoice: '' } },
  ];
}
export const seedHired: Record<string, Record<string, Agent['status']>> = { ws_aih: { listings: 'active', market: 'active' }, ws_dental: { seo: 'active' }, ws_auto: {} };

export const seedMe: Me = { user: { id: 'u_approver_b', name: 'Approver B', email: 'approver.b@example.com' }, memberships: [{ workspaceId: 'ws_aih', role: 'admin' }, { workspaceId: 'ws_dental', role: 'admin' }, { workspaceId: 'ws_auto', role: 'admin' }] };

export function seedRuns(): Run[] {
  const g = defaultGuardrails;
  return [
    { id: 'run_seed1', workspaceId: 'ws_aih', agentId: 'market', missionId: 'market_competitors', status: 'completed', inputs: { competitors: ['Vendasta', 'Thryv'] }, guardrails: g, steps: [
      { id: 's1', title: 'Check competitor sites', status: 'done', startedAt: iso(-1500), endedAt: iso(-1498), logs: [{ at: iso(-1499), level: 'info', message: 'Fetched 2 competitor sites' }] },
      { id: 's2', title: 'Summarize changes', status: 'done', startedAt: iso(-1498), endedAt: iso(-1497), logs: [{ at: iso(-1497), level: 'info', message: '3 changes found' }] }],
      artifacts: [{ id: 'art_seed1', runId: 'run_seed1', type: 'report', title: 'Competitor changes: Vendasta, Thryv', content: '## What changed\n- Vendasta updated pricing page\n- Thryv launched a new AI assistant page', status: 'published' }],
      handoffs: [{ id: 'h_seed1', fromAgentId: 'market', toAgentId: 'listings', missionId: 'listings_create', reason: 'Found a new SaaS directory: example.com/agent-hub', prefilledInputs: { productName: 'Agent Console', website: 'https://example.com' } }],
      creditsUsed: 11, startedBy: 'Schedule', createdAt: iso(-1500), updatedAt: iso(-1497) },
    { id: 'run_seed2', workspaceId: 'ws_dental', agentId: 'seo', missionId: 'seo_citations', status: 'awaiting_plan_approval', inputs: { businessName: 'Brightsmile Dental', locations: ['Pune'] }, guardrails: g,
      plan: { summary: 'Submit Brightsmile Dental to 3 local citation sources.', estimatedCredits: 18, steps: [{ title: 'Prepare NAP data', detail: 'Name, address, phone consistency' }, { title: 'Draft submissions', detail: 'One per source' }], targets: [{ id: 't1', label: 'example.com/local-directory', selected: true }, { id: 't2', label: 'example.com/health-finder', selected: true }, { id: 't3', label: 'example.com/city-guide', selected: true }] },
      steps: [{ id: 's1', title: 'Plan', status: 'waiting_approval', logs: [] }], artifacts: [], handoffs: [], creditsUsed: 2, startedBy: 'Approver B', createdAt: iso(-30), updatedAt: iso(-29) },
  ];
}
export function seedApprovals(): Approval[] {
  return [{ id: 'apr_seed1', workspaceId: 'ws_dental', runId: 'run_seed2', kind: 'plan', reason: 'Approval mode requires plan approval', status: 'pending', requestedAt: iso(-29) }];
}
export function seedSchedules(): Schedule[] {
  return [
    { id: 'sch_comp', workspaceId: 'ws_aih', agentId: 'market', missionId: 'market_competitors', inputs: { competitors: ['Vendasta', 'Thryv'] }, cadence: { type: 'weekly', days: [2, 4], time: '09:00', timezone: 'Asia/Kolkata' }, paused: false, nextRunAt: iso(60 * 24), lastRunId: 'run_seed1' },
    { id: 'sch_daily', workspaceId: 'ws_aih', agentId: 'market', missionId: 'market_daily', inputs: {}, cadence: { type: 'daily', time: '08:00', timezone: 'Asia/Kolkata' }, paused: false, nextRunAt: iso(60 * 22) },
  ];
}
export function seedLearning(): LearningItem[] {
  return [
    { id: 'l1', agentId: 'seo', title: 'AI assistants favour pages with clear FAQs', summary: 'Structured Q&A sections are being cited more often. Adding to next month\'s briefs.', source: 'https://example.com/search-update', learnedAt: iso(-60 * 20) },
    { id: 'l2', agentId: 'seo', title: 'Search guideline update on local reviews', summary: 'Fresh, detailed reviews weigh more in local results.', learnedAt: iso(-60 * 50) },
  ];
}
export function seedAudit(): AuditEvent[] {
  return [{ id: 'au1', workspaceId: 'ws_aih', actor: 'Schedule', action: 'run.started', target: 'Competitor watch', at: iso(-1500) }];
}
