import { Upload, ClipboardCheck, FileText, Gavel, CheckCircle2 } from "lucide-react";

export const STEPS = [
  { n: 1, label: "Intake Source Package", icon: Upload },
  { n: 2, label: "Confirm Extracted Fields", icon: ClipboardCheck },
  { n: 3, label: "Generate Digital Prospectus", icon: FileText },
  { n: 4, label: "Capture Decision Trail", icon: Gavel },
];

export default function Stepper({ active, done, onSelect }) {
  return (
    <div className="grid grid-cols-4 overflow-hidden rounded-lg border border-slate-200 bg-white">
      {STEPS.map(({ n, label, icon: Icon }) => {
        const isActive = n === active;
        const isDone = done.includes(n);
        const cls = isActive ? "bg-navy-900 text-white" : isDone ? "bg-emerald-50 text-emerald-800" : "bg-white text-slate-500";
        return (
          <button key={n} onClick={() => onSelect(n)}
            className={`flex items-center justify-between border-r border-slate-200 px-4 py-3 text-left text-sm font-semibold last:border-r-0 ${cls}`}>
            <span className="flex items-center gap-2"><Icon className="h-4 w-4" />{n}. {label}</span>
            {isDone && !isActive && <CheckCircle2 className="h-4 w-4 text-emerald-600" />}
          </button>
        );
      })}
    </div>
  );
}
