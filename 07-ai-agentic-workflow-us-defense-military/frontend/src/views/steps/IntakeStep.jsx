import { useState } from "react";
import { UploadCloud, FileText, Sparkles, Plus } from "lucide-react";
import { Spinner } from "../../components/ui";
import StepTitle from "./StepTitle";

export default function IntakeStep({ api, opp, busy, run, notify, onNew }) {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("EXAMPLE - Example Defense Client demand request");
  const [drag, setDrag] = useState(false);

  const useExample = async () => {
    const txt = await (await fetch("/client_requirement.EXAMPLE.txt")).text();
    setFile(new File([txt], "client_requirement.EXAMPLE.txt", { type: "text/plain" }));
    notify("Loaded the EXAMPLE Client Requirement package (REQ-US-DEF-2026-EXAMPLE).");
  };

  const start = () => run("Uploading and extracting", async () => {
    const o = await api.createOpportunity({ title, client: "Example Defense Client" });
    await api.uploadDocument(o.id, file);
    const job = await api.extract(o.id);
    return { ...job, opportunityId: o.id };
  }, { waitJob: true });

  const extracting = opp?.status === "extracting";
  return (
    <div>
      <StepTitle n={1} title="Intake Source Package" sub="RFQ PDFs, spreadsheets, emails or parts lists. Files are sha256-fingerprinted; the AI agent gets IDs and key-protected download links, not embedded data." />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-4">
          <label className="label">Opportunity title</label>
          <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
          <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); setFile(e.dataTransfer.files[0]); }}
            className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 text-center ${drag ? "border-emerald-500 bg-emerald-50" : "border-slate-300 bg-slate-50"}`}>
            <UploadCloud className="h-10 w-10 text-slate-400" />
            <p className="mt-2 text-sm font-semibold text-slate-700">Drag &amp; drop the Client Requirement package</p>
            <p className="text-xs text-slate-500">or</p>
            <div className="mt-2 flex gap-2">
              <label className="btn-outline cursor-pointer">Browse files<input type="file" className="hidden" onChange={(e) => setFile(e.target.files[0])} /></label>
              <button className="btn-outline" onClick={useExample}><FileText className="h-4 w-4" />Use EXAMPLE package</button>
            </div>
            {file && <p className="mt-3 text-sm text-emerald-700">Selected: <b>{file.name}</b> ({file.size.toLocaleString()} bytes)</p>}
          </div>
          <button className="btn-primary" disabled={!file || !!busy} onClick={start}>
            {busy ? <Spinner /> : <Sparkles className="h-4 w-4" />} Start Intake &amp; Extract with AI
          </button>
          {busy && (
            <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800">
              <div className="flex items-center gap-2 font-semibold"><Spinner /> {busy}</div>
              <div className="mt-1 text-xs">Runs on the server - the Doc-Extraction agent claims the job from the queue. You can leave this page.</div>
            </div>
          )}
        </div>
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
            <div className="label mb-2">What happens</div>
            <ol className="list-decimal space-y-1 pl-4">
              <li>Opportunity created in <b>intake</b></li>
              <li>Package stored + sha256 fingerprint</li>
              <li><b>extract</b> job queued (Postgres SKIP LOCKED)</li>
              <li>AI agent posts the 25-field Opportunity Draft</li>
              <li>Backend validates it (HTTP 422 on any contract break)</li>
            </ol>
          </div>
          {opp && (
            <div className="rounded-lg border border-slate-200 p-4 text-sm">
              <div className="label mb-1">Current: {opp.ga_code}</div>
              {(opp.documents || []).map((d) => <div key={d.id} className="truncate text-slate-600">📄 {d.filename} · {String(d.sha256).slice(0, 12)}…</div>)}
              {extracting && <div className="mt-2 flex items-center gap-2 text-blue-700"><Spinner /> Still extracting…</div>}
              <button className="btn-outline mt-3" onClick={onNew}><Plus className="h-4 w-4" />New intake</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
