// Demo / Mock mode: an in-memory copy of the backend contract, so every screen works with no backend.
// Uses the same EXAMPLE fixtures the backend tests and contracts/validate.py use.
import draftFixture from "./fixtures/opportunity_draft.EXAMPLE.json";
import prospectusFixture from "./fixtures/digital_prospectus.EXAMPLE.json";

const clone = (x) => JSON.parse(JSON.stringify(x));
const now = () => new Date().toISOString();
const TRANSITIONS = {
  intake: ["extracting"], extracting: ["in_review", "intake"], in_review: ["gate_a_queue", "extracting"],
  gate_a_queue: ["prospectus_running", "decided", "in_review"], prospectus_running: ["gate_a_queue"],
  decided: ["handed_off", "gate_a_queue"], handed_off: [],
};
let seq = 3;
let jobSeq = 0;
const db = {
  opps: [
    { id: 1, ga_code: "GA-EX001", title: "EXAMPLE Client Requirement - price list", client: "Example Defense Client",
      rfq_number: "REQ-US-DEF-2026-EXAMPLE", status: "gate_a_queue", draft: clone(draftFixture), prospectus: clone(prospectusFixture),
      draft_confirmed: true, lines: [], documents: [{ id: 1, filename: "client_requirement.EXAMPLE.txt", size_bytes: 958, sha256: "f8dde104f3787427" }], decisions: [] },
    { id: 2, ga_code: "GA-EX002", title: "EXAMPLE Client Requirement - spares, 3 parts", client: "Example Defense Client",
      rfq_number: "REQ-US-DEF-2026-EXAMPLE", status: "in_review", draft: clone(draftFixture), prospectus: null,
      draft_confirmed: false, lines: [], documents: [], decisions: [] },
  ],
  jobs: {},
  audit: [],
  suppliers: [
    { id: 1, name: "Example Aero Parts Co", cage: "0EXMP", status: "active", on_time_delivery_pct: 96.5, notes: "EXAMPLE DATA", is_example: true },
    { id: 2, name: "Example Defense Supply LLC", cage: "0EXM2", status: "active", on_time_delivery_pct: 88.0, notes: "EXAMPLE DATA", is_example: true },
    { id: 3, name: "Example Precision Machining", cage: "0EXM3", status: "active", on_time_delivery_pct: 72.0, notes: "EXAMPLE DATA", is_example: true },
  ],
};
db.opps.forEach((o) => (o.lines = linesOf(o.draft)));

function linesOf(draft) {
  return (draft?.["NSN Part Number Extract"]?.nsn_part_number_pairs || []).map((p) => ({ ...p, part_number: p.part_number.replace(/^PN:\s*/i, "") }));
}
function log(actor, action, id, detail) {
  db.audit.unshift({ id: db.audit.length + 1, actor, action, entity: "opportunity", entity_id: id, detail, at: now() });
}
function fail(status, msg) {
  const e = new Error(`HTTP ${status}: ${msg}`);
  e.status = status;
  throw e;
}
function get(id) {
  const o = db.opps.find((x) => x.id === Number(id));
  if (!o) fail(404, "opportunity not found");
  return o;
}
function move(o, to, actor) {
  if (!TRANSITIONS[o.status].includes(to)) fail(409, `illegal transition ${o.status} -> ${to}`);
  log(actor, "status_change", o.id, { frm: o.status, to });
  o.status = to;
}
function out(o) {
  return { ...clone(o), allowed_next: TRANSITIONS[o.status], has_prospectus: !!o.prospectus,
    band: o.prospectus?.band, evidence_coverage: o.prospectus?.metricsUsed?.evidenceCoveragePercentage };
}
function runAgent(type, o, ms) {
  const id = ++jobSeq;
  db.jobs[id] = { id, type, status: "processing", attempts: 1, opportunityId: o.id };
  setTimeout(() => {
    if (type === "extract") {
      o.draft = clone(draftFixture);
      o.lines = linesOf(o.draft);
      o.rfq_number = o.draft["RFQ Number"];
      move(o, "in_review", "cursor-ai-agent (demo)");
    } else {
      o.prospectus = clone(prospectusFixture);
      move(o, "gate_a_queue", "cursor-ai-agent (demo)");
    }
    db.jobs[id].status = "done";
  }, ms);
  return { jobId: id, status: "queued" };
}
const delay = (v, ms = 150) => new Promise((r) => setTimeout(() => r(v), ms));

export const mockApi = {
  mode: "mock",
  health: () => delay({ ok: true, mock: true }),
  listOpportunities: () => delay([...db.opps].reverse().map(out)),
  getOpportunity: (id) => delay(out(get(id))),
  createOpportunity: (body) => {
    const id = ++seq;
    const o = { id, ga_code: `GA-${String(id).padStart(4, "0")}`, client: null, rfq_number: null, status: "intake",
      draft: null, prospectus: null, draft_confirmed: false, lines: [], documents: [], decisions: [], ...body };
    db.opps.push(o);
    log("operator@example.com", "opportunity_created", id);
    return delay(out(o));
  },
  uploadDocument: (id, file) => {
    const o = get(id);
    const d = { id: o.documents.length + 1, filename: file.name, size_bytes: file.size, sha256: "demo-" + file.size.toString(16) };
    o.documents.push(d);
    log("operator@example.com", "document_uploaded", o.id, { filename: file.name });
    return delay(d);
  },
  extract: (id) => {
    const o = get(id);
    if (!o.documents.length) fail(409, "upload a document first");
    move(o, "extracting", "operator@example.com");
    return delay(runAgent("extract", o, 1800));
  },
  saveDraft: (id, draft) => {
    const o = get(id);
    if (o.status !== "in_review") fail(409, "draft is editable only in in_review");
    o.draft = clone(draft);
    o.lines = linesOf(draft);
    log("operator@example.com", "draft_edited", o.id);
    return delay(out(o));
  },
  confirm: (id) => {
    const o = get(id);
    o.draft_confirmed = true;
    move(o, "gate_a_queue", "operator@example.com");
    return delay(out(o));
  },
  prospectus: (id) => {
    const o = get(id);
    move(o, "prospectus_running", "operator@example.com");
    return delay(runAgent("prospectus", o, 2200));
  },
  decide: (id, decision, notes) => {
    const o = get(id);
    if (!o.prospectus) fail(409, "prospectus required before a decision");
    move(o, "decided", "reviewer@example.com");
    o.decisions.push({ decision, notes, decided_by: "reviewer@example.com", at: now() });
    return delay(out(o));
  },
  handoff: (id) => { const o = get(id); move(o, "handed_off", "operator@example.com"); return delay(out(o)); },
  reopen: (id) => { const o = get(id); move(o, "gate_a_queue", "operator@example.com"); return delay(out(o)); },
  job: (id) => delay({ ...db.jobs[id] }, 100),
  audit: (id) => delay(db.audit.filter((a) => a.entity_id === Number(id))),
  suppliers: () => delay(clone(db.suppliers)),
  addSupplier: (body) => {
    const s = { id: db.suppliers.length + 1, status: "active", on_time_delivery_pct: null, is_example: true, ...body };
    db.suppliers.push(s);
    return delay({ id: s.id });
  },
};
