import { FileText, RefreshCw, ArrowRight, ExternalLink, Trophy } from "lucide-react";
import { Badge, Panel, Spinner } from "../../components/ui";
import StepTitle from "./StepTitle";

const sig = (p, source) => (p.signals || []).filter((s) => (s.source || s.label) === source)
  .map((s) => ({ dir: s.direction || s.polarity, quote: s.quote }));
const BAND_TONE = { Pursue: "emerald", Partial: "amber", Weak: "red" };

function Signals({ items }) {
  return <ul className="mt-1 space-y-0.5">{items.map((s, i) => (
    <li key={i}><b className={s.dir === "+" ? "text-emerald-700" : "text-red-600"}>{s.dir}</b> {s.quote}</li>))}</ul>;
}

export default function ProspectusStep({ opp, busy, run, api, onNext }) {
  if (!opp) return <StepTitle n={3} title="Generate Digital Prospectus" sub="Select or create an opportunity first." />;
  const p = opp.prospectus;
  const m = p?.metricsUsed || {};
  const running = opp.status === "prospectus_running";
  const canGenerate = opp.status === "gate_a_queue";
  const best = p?.supplierOverview?.topSuppliers?.[0];
  const generate = () => run("Generating Digital Prospectus", () => api.prospectus(opp.id), { waitJob: true });
  const openJson = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(p, null, 2)], { type: "application/json" }));
    window.open(url, "_blank");
  };

  return (
    <div>
      <StepTitle n={3} title="Generate Digital Prospectus"
        sub="AI agent -> Client MCP: get_opportunity_nsn_pairs -> build_digital_prospectus -> get_prospectus_job -> save_prospectus_narrative. 23-key JSON, 6 signals, 10 review questions." />
      {!p && (
        <div className="rounded-xl border border-dashed border-slate-300 p-10 text-center">
          {running || busy ? <div className="flex items-center justify-center gap-2 text-blue-700"><Spinner /> {busy || "AI agent is building the prospectus..."}</div>
            : <>
              <p className="mb-4 text-sm text-slate-600">{canGenerate ? "Draft confirmed. Score suppliers on bench against this Client Requirement." : `Status ${opp.status}: confirm the draft in step 2 first.`}</p>
              <button className="btn-primary" disabled={!canGenerate} onClick={generate}><FileText className="h-4 w-4" />Generate Digital Prospectus</button>
            </>}
        </div>
      )}
      {p && (
        <>
          <div className="overflow-hidden rounded-xl border-2 border-navy-900">
            <div className="flex items-center justify-between bg-navy-900 px-5 py-4 text-white">
              <div>
                <div className="text-lg font-bold">Gate A Digital Prospectus</div>
                <div className="text-xs text-blue-200">Primary decision document · {opp.client || "Client"} · {opp.rfq_number || "RFQ TBD"} · {opp.ga_code}</div>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={BAND_TONE[p.band] || "slate"}>{p.band}</Badge>
                <Badge tone="blue">score {p.overallScore}</Badge>
                <Badge tone="slate">{p.confidence} confidence</Badge>
              </div>
            </div>
            <div className="grid gap-4 bg-white p-5 md:grid-cols-2">
              <Panel tone="emerald" title="BLUF Recommendation"><b>{p.band} — </b>{p.recommendedAction}<div className="mt-1 text-xs opacity-80">{p.rationale}</div></Panel>
              <Panel tone="blue" title="Sourceability Segmentation">
                {m.knownSourceNsnCount ?? "?"} known-source vs {m.newSourceNsnCount ?? "?"} new-source NSNs
                <Signals items={sig(p, "Sourceability")} />
              </Panel>
              <Panel tone="emerald" title="Supplier / Quote / PO History">
                {m.activeSuppliers ?? "?"} of {m.knownSuppliers ?? "?"} suppliers on bench active · {m.quoteMatchedNsnCount ?? "?"} quote-matched · {m.purchaseHistoryNsnCount ?? "?"} with PO history
                <Signals items={sig(p, "Supplier / quote / PO")} />
              </Panel>
              <Panel tone="violet" title="Evidence Completeness">
                {p.band} · coverage {m.evidenceCoveragePercentage ?? "?"}% · {p.evidenceStatus}
                <Signals items={sig(p, "Evidence")} />
              </Panel>
              <Panel tone="red" title="Risk & Strategic Factor">
                Risk: {opp.draft?.["Risk Factor"] || "not set"} / 10 · Strategic: {opp.draft?.["Strategic Factor"] || m.strategicFactor || "not set"} / 10
                <div className="mt-1 text-xs">Sole-source NSNs: {m.soleSourceNsnCount ?? 0} · NSNs missing quotes: {m.missingQuoteNsnCount ?? 0}</div>
              </Panel>
              <Panel tone="slate" title="Human Approval Block">
                {opp.status === "decided" || opp.status === "handed_off"
                  ? `Decided: ${opp.decisions?.at(-1)?.decision} by ${opp.decisions?.at(-1)?.decided_by}`
                  : "Awaiting reviewer decision — the AI recommendation is advisory only. A human reviewer decides."}
              </Panel>
              {best && (
                <div className="md:col-span-2">
                  <Panel tone="amber" title="Best tender × best onboarded supplier">
                    <span className="inline-flex items-center gap-2"><Trophy className="h-4 w-4" /><b>{best.name}</b> (CAGE {best.cage}) · supplier score {best.score}</span>
                    {" "}· estimated revenue ${Number(m.estimatedRevenue || 0).toLocaleString()}
                  </Panel>
                </div>
              )}
            </div>
            <div className="border-t border-slate-200 bg-slate-50 p-5">
              <div className="label mb-2">10 human review questions</div>
              <ol className="grid list-decimal gap-x-8 gap-y-1 pl-5 text-sm text-slate-700 md:grid-cols-2">
                {(p.humanReviewQuestions || []).map((q, i) => <li key={i}>{q}</li>)}
              </ol>
            </div>
          </div>
          <div className="mt-5 flex gap-3">
            <button className="btn-primary" disabled={!canGenerate || !!busy} onClick={generate}>{busy ? <Spinner /> : <RefreshCw className="h-4 w-4" />}Regenerate Prospectus</button>
            <button className="btn-outline" onClick={openJson}><ExternalLink className="h-4 w-4" />Open Digital Prospectus (JSON)</button>
            <button className="btn-emerald ml-auto" onClick={onNext}>Next: Capture Decision<ArrowRight className="h-4 w-4" /></button>
          </div>
        </>
      )}
    </div>
  );
}
