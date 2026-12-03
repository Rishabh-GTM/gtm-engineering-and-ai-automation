import { useEffect, useState } from "react";
import { Save, ArrowRight, RotateCcw } from "lucide-react";
import { Spinner } from "../../components/ui";
import StepTitle from "./StepTitle";

export const DRAFT_FIELDS = ["Business Unit", "Client", "Bidding Company", "Contact", "Parts Estimation", "Part Number",
  "Description", "Opportunity Description", "Quantity", "Proj. Due Date", "Proj. Due Time", "Est. REV ($)", "Est. GP ($)",
  "Project Length", "B&P Hours", "One Time", "Programmatic", "Proposal Required", "Bid Before", "Won Before",
  "RFQ Number", "Strategic Factor", "Risk Factor", "Why?", "Opportunity Notes"];
const WIDE = new Set(["Opportunity Description", "Opportunity Notes", "Why?", "Parts Estimation"]);

export default function ConfirmFieldsStep({ opp, busy, run, api }) {
  const [draft, setDraft] = useState(null);
  useEffect(() => { setDraft(opp?.draft ? JSON.parse(JSON.stringify(opp.draft)) : null); }, [opp]);

  if (!opp?.draft || !draft) return (
    <div><StepTitle n={2} title="Confirm Extracted Fields" /><p className="text-sm text-slate-500">No draft yet - run step 1 first.</p></div>
  );
  const editable = opp.status === "in_review";
  const pairs = draft["NSN Part Number Extract"]?.nsn_part_number_pairs || [];
  const setField = (k, v) => setDraft({ ...draft, [k]: v });
  const setPair = (i, k, v) => {
    const next = pairs.map((p, j) => (j === i ? { ...p, [k]: v } : p));
    setDraft({ ...draft, "NSN Part Number Extract": { ...draft["NSN Part Number Extract"], nsn_part_number_pairs: next } });
  };
  const filled = DRAFT_FIELDS.filter((k) => draft[k]).length;

  return (
    <div>
      <StepTitle n={2} title="Confirm Extracted Fields"
        sub={`25-field Opportunity Draft from the Doc-Extraction agent · ${filled}/25 fields have evidence · empty = not in the source (never guessed)`} />
      {!editable && <div className="mb-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">Read-only: status is <b>{opp.status}</b>. Fields are editable only in <b>in_review</b>.</div>}
      <div className="grid gap-6 xl:grid-cols-5">
        <div className="grid grid-cols-2 gap-3 xl:col-span-3">
          {DRAFT_FIELDS.map((k) => (
            <div key={k} className={WIDE.has(k) ? "col-span-2" : ""}>
              <div className="label flex justify-between"><span>{k}</span>
                {draft.evidenceMap?.[k] && <span className="normal-case tracking-normal text-emerald-600" title={draft.evidenceMap[k]}>evidence ✓</span>}
              </div>
              <input className="input mt-0.5" disabled={!editable} value={draft[k] ?? ""} onChange={(e) => setField(k, e.target.value)} />
            </div>
          ))}
        </div>
        <div className="xl:col-span-2">
          <div className="label mb-2">NSN Part Number Extract ({pairs.length} line items)</div>
          <div className="overflow-hidden rounded-lg border border-slate-200">
            <table className="w-full">
              <thead><tr><th className="th">#</th><th className="th">NSN</th><th className="th">Part Number</th><th className="th">Qty</th></tr></thead>
              <tbody>
                {pairs.map((p, i) => (
                  <tr key={i}>
                    <td className="td text-slate-400">{i + 1}</td>
                    {["nsn", "part_number", "quantity"].map((k) => (
                      <td key={k} className="td"><input className={`input ${k === "nsn" ? "min-w-[10.5rem]" : k === "quantity" ? "w-16" : ""}`} disabled={!editable} value={p[k]} onChange={(e) => setPair(i, k, e.target.value)} /></td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {draft.summary && <p className="mt-3 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800"><b>Agent summary:</b> {draft.summary}</p>}
        </div>
      </div>
      <div className="mt-6 flex gap-3">
        <button className="btn-outline" disabled={!editable || !!busy} onClick={() => run("Saving fields", () => api.saveDraft(opp.id, draft))}>
          <Save className="h-4 w-4" />Save Fields
        </button>
        <button className="btn-primary" disabled={!editable || !!busy}
          onClick={() => run("Confirming", async () => { await api.saveDraft(opp.id, draft); return api.confirm(opp.id); })}>
          {busy ? <Spinner /> : <ArrowRight className="h-4 w-4" />}Confirm &amp; Next Stage
        </button>
        <button className="btn-outline" disabled={!editable || !!busy} onClick={() => setDraft(JSON.parse(JSON.stringify(opp.draft)))}>
          <RotateCcw className="h-4 w-4" />Reset
        </button>
      </div>
    </div>
  );
}
