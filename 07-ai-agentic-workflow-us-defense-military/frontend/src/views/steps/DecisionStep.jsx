import { useEffect, useState } from "react";
import { CheckCircle2, CircleDot, XCircle, Send, RotateCcw } from "lucide-react";
import { Badge, Spinner } from "../../components/ui";
import StepTitle from "./StepTitle";

const OPTIONS = [
  { id: "pass", label: "Pass", icon: CheckCircle2, cls: "border-emerald-500 bg-emerald-50 text-emerald-800" },
  { id: "partial", label: "Partial", icon: CircleDot, cls: "border-amber-500 bg-amber-50 text-amber-800" },
  { id: "no_bid", label: "No-Bid", icon: XCircle, cls: "border-red-500 bg-red-50 text-red-700" },
];

export default function DecisionStep({ opp, busy, run, api }) {
  const [choice, setChoice] = useState("pass");
  const [notes, setNotes] = useState("");
  const [audit, setAudit] = useState([]);
  useEffect(() => { if (opp) api.audit(opp.id).then(setAudit).catch(() => setAudit([])); }, [opp, api]);
  if (!opp) return <StepTitle n={4} title="Capture Decision Trail" sub="Select an opportunity first." />;
  const canDecide = opp.status === "gate_a_queue" && opp.prospectus;

  return (
    <div>
      <StepTitle n={4} title="Capture Decision Trail" sub="Human-only Gate A approval. The AI band is stored next to the human decision for audit." />
      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <div className="label mb-2">Gate A decision {opp.prospectus && <>· AI advisory band: <Badge tone="blue">{opp.prospectus.band}</Badge></>}</div>
          <div className="grid grid-cols-3 gap-3">
            {OPTIONS.map(({ id, label, icon: Icon, cls }) => (
              <button key={id} disabled={!canDecide} onClick={() => setChoice(id)}
                className={`flex flex-col items-center gap-1 rounded-xl border-2 p-4 text-sm font-bold disabled:opacity-40 ${choice === id ? cls : "border-slate-200 text-slate-600"}`}>
                <Icon className="h-6 w-6" />{label}
              </button>
            ))}
          </div>
          <textarea className="input mt-3 h-24" disabled={!canDecide} placeholder="Reviewer notes (e.g. best tender x best onboarded supplier confirmed)"
            value={notes} onChange={(e) => setNotes(e.target.value)} />
          <div className="mt-3 flex flex-wrap gap-3">
            <button className="btn-primary" disabled={!canDecide || !!busy} onClick={() => run("Recording decision", () => api.decide(opp.id, choice, notes))}>
              {busy ? <Spinner /> : <CheckCircle2 className="h-4 w-4" />}Record Decision
            </button>
            <button className="btn-emerald" disabled={opp.status !== "decided" || !!busy} onClick={() => run("Handing off", () => api.handoff(opp.id))}>
              <Send className="h-4 w-4" />Hand off to Client system
            </button>
            <button className="btn-outline" disabled={opp.status !== "decided" || !!busy} onClick={() => run("Reopening", () => api.reopen(opp.id))}>
              <RotateCcw className="h-4 w-4" />Reopen
            </button>
          </div>
          {!canDecide && !["decided", "handed_off"].includes(opp.status) && <p className="mt-3 text-xs text-slate-500">A decision needs a prospectus and status gate_a_queue (the backend returns HTTP 409 otherwise).</p>}
          {(opp.decisions || []).length > 0 && (
            <div className="mt-5 rounded-lg border border-slate-200 p-4">
              <div className="label mb-2">Decision trail</div>
              {opp.decisions.map((d, i) => (
                <div key={i} className="text-sm text-slate-700"><Badge tone={d.decision === "pass" ? "emerald" : d.decision === "partial" ? "amber" : "red"}>{d.decision}</Badge> by {d.decided_by} · {String(d.at).slice(0, 19).replace("T", " ")} {d.notes && `· "${d.notes}"`}</div>
              ))}
              {opp.status === "handed_off" && <div className="mt-2 text-sm font-semibold text-emerald-700">✓ Handed off to the Client system of record</div>}
            </div>
          )}
        </div>
        <div>
          <div className="label mb-2">Audit log ({audit.length} events)</div>
          <div className="max-h-96 overflow-auto rounded-lg border border-slate-200">
            <table className="w-full">
              <thead className="sticky top-0"><tr><th className="th">Time</th><th className="th">Actor</th><th className="th">Action</th><th className="th">Detail</th></tr></thead>
              <tbody>
                {audit.map((a) => (
                  <tr key={a.id}>
                    <td className="td whitespace-nowrap text-xs">{String(a.at).slice(11, 19)}</td>
                    <td className="td text-xs">{a.actor}</td>
                    <td className="td text-xs font-semibold">{a.action}</td>
                    <td className="td text-xs text-slate-500">{a.detail ? (a.detail.frm ? `${a.detail.frm} → ${a.detail.to}` : JSON.stringify(a.detail).slice(0, 60)) : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
