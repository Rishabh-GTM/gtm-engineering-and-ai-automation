import { CheckCircle2, X, AlertTriangle } from "lucide-react";

export function Badge({ tone = "slate", children }) {
  const tones = {
    slate: "bg-slate-100 text-slate-700", emerald: "bg-emerald-100 text-emerald-800", amber: "bg-amber-100 text-amber-800",
    red: "bg-red-100 text-red-700", blue: "bg-blue-100 text-blue-800", navy: "bg-navy-900 text-white",
  };
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>;
}

export const STATUS_TONE = {
  intake: "slate", extracting: "blue", in_review: "amber", gate_a_queue: "blue",
  prospectus_running: "blue", decided: "emerald", handed_off: "navy",
};

export function Toast({ toast, onClose }) {
  if (!toast) return null;
  const err = toast.kind === "error";
  return (
    <div className="fixed right-6 top-20 z-50 flex w-96 items-start gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xl">
      {err ? <AlertTriangle className="h-6 w-6 shrink-0 text-red-600" /> : <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-600" />}
      <div className="flex-1">
        <div className="text-sm font-bold text-slate-900">{err ? "Error" : "Success"}</div>
        <div className="text-sm text-slate-600">{toast.message}</div>
      </div>
      <button onClick={onClose} aria-label="close"><X className="h-4 w-4 text-slate-500" /></button>
    </div>
  );
}

export function Panel({ tone, title, children }) {
  const tones = {
    emerald: "border-emerald-200 bg-emerald-50 text-emerald-800",
    blue: "border-blue-200 bg-blue-50 text-blue-800",
    red: "border-red-200 bg-red-50 text-red-700",
    violet: "border-violet-200 bg-violet-50 text-violet-800",
    slate: "border-slate-200 bg-slate-50 text-slate-700",
    amber: "border-amber-200 bg-amber-50 text-amber-800",
  };
  return (
    <div className={`rounded-lg border p-4 ${tones[tone]}`}>
      <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-600">{title}</div>
      <div className="text-sm leading-relaxed">{children}</div>
    </div>
  );
}

export function Spinner() {
  return <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-emerald-600" />;
}
