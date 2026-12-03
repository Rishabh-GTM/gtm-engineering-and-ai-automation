import { useCallback, useEffect, useState } from "react";
import { waitForJob } from "../api/client";
import { Badge, STATUS_TONE } from "../components/ui";
import Stepper from "../components/Stepper";
import IntakeStep from "./steps/IntakeStep";
import ConfirmFieldsStep from "./steps/ConfirmFieldsStep";
import ProspectusStep from "./steps/ProspectusStep";
import DecisionStep from "./steps/DecisionStep";

function stepFor(o) {
  if (!o || ["intake", "extracting"].includes(o.status)) return 1;
  if (o.status === "in_review") return 2;
  if (["gate_a_queue", "prospectus_running"].includes(o.status)) return 3;
  return 4;
}
const doneFor = (o) => [1, 2, 3, 4].filter((n) => n < stepFor(o) || (o?.status === "handed_off" && n === 4));

export default function Workbench({ api, notify }) {
  const [opps, setOpps] = useState([]);
  const [opp, setOpp] = useState(null);
  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState("");

  const refreshList = useCallback(() => api.listOpportunities().then(setOpps), [api]);
  const load = useCallback(async (id, jump = true) => {
    const o = await api.getOpportunity(id);
    setOpp(o);
    if (jump) setStep(stepFor(o));
    refreshList();
    return o;
  }, [api, refreshList]);

  useEffect(() => {
    api.listOpportunities().then((list) => {
      setOpps(list);
      const first = list.find((o) => o.status === "gate_a_queue" && o.has_prospectus) || list[0];
      if (first) load(first.id).then((o) => notify(`Loaded ${o.ga_code} (${o.title}).`));
    }).catch((e) => notify(e.message, "error"));
  }, [api, load, notify]);

  // run an action, optionally wait for the AI agent job it queued, then reload
  const run = async (label, fn, { waitJob = false, after } = {}) => {
    setBusy(label);
    try {
      const res = await fn();
      if (waitJob && res?.jobId) {
        const j = await waitForJob(api, res.jobId, (x) => setBusy(`${label} - AI agent job #${x.id ?? res.jobId}: ${x.status}`));
        if (j.status === "failed") notify(`AI agent job failed: ${j.error || "see audit log"}`, "error");
      }
      const id = res?.opportunityId || after || opp?.id;
      if (id) await load(id);
      return res;
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="space-y-5">
      <section className="flex items-start justify-between gap-6 rounded-xl bg-gradient-to-r from-blue-50 to-slate-50 p-6">
        <div>
          <div className="text-xs font-bold uppercase tracking-widest text-blue-700">Client · Gate A Intake &amp; Prospectus · Operator Workbench</div>
          <h1 className="mt-1 text-2xl font-extrabold text-slate-900">Gate A Intake &amp; Prospectus</h1>
          <p className="mt-1 text-sm text-slate-600">Drag in the Client Requirement package, let the AI agents extract and score it, capture the human decision trail.</p>
        </div>
        <div className="card w-96 p-4">
          <div className="label">Active opportunity</div>
          <select className="input mt-1 font-semibold" value={opp?.id || ""} onChange={(e) => e.target.value && load(Number(e.target.value))}>
            <option value="">— select —</option>
            {opps.map((o) => <option key={o.id} value={o.id}>{o.ga_code} · {o.title}</option>)}
          </select>
          {opp && (
            <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
              <span>{opp.client || "Client TBD"} · {opp.rfq_number || "RFQ TBD"}</span>
              <Badge tone={STATUS_TONE[opp.status]}>{opp.status}</Badge>
            </div>
          )}
        </div>
      </section>

      <Stepper active={step} done={doneFor(opp)} onSelect={setStep} />

      <section className="card p-6">
        {step === 1 && <IntakeStep api={api} opp={opp} busy={busy} run={run} notify={notify} onNew={() => setOpp(null)} />}
        {step === 2 && <ConfirmFieldsStep opp={opp} busy={busy} run={run} api={api} />}
        {step === 3 && <ProspectusStep opp={opp} busy={busy} run={run} api={api} onNext={() => setStep(4)} />}
        {step === 4 && <DecisionStep opp={opp} busy={busy} run={run} api={api} />}
      </section>
    </div>
  );
}
