import { useCallback, useEffect, useState } from "react";
import { ShieldCheck, Workflow, Users, Wifi, FlaskConical, Bell } from "lucide-react";
import { detectApi, liveApi, mockApi, FORCE_MOCK, API_URL } from "./api/client";
import { Toast } from "./components/ui";
import Workbench from "./views/Workbench";
import Suppliers from "./views/Suppliers";

const TABS = [
  { id: "workbench", label: "Intake & Prospectus Workbench", icon: Workflow },
  { id: "suppliers", label: "Suppliers on Bench", icon: Users },
];

export default function App() {
  const [api, setApi] = useState(null);
  const [tab, setTab] = useState("workbench");
  const [toast, setToast] = useState(null);

  useEffect(() => { detectApi().then(setApi); }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);

  const notify = useCallback((message, kind = "ok") => setToast({ message, kind }), []);
  const toggleMode = async () => {
    if (api.mode === "mock") {
      try { await liveApi.health(); setApi(liveApi); notify(`Connected to the live API at ${API_URL}`); }
      catch { notify(`Live API not reachable at ${API_URL} - staying in Demo mode`, "error"); }
    } else { setApi(mockApi); notify("Switched to Demo / Mock mode (EXAMPLE data, no backend)"); }
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 bg-navy-900 text-white shadow">
        <div className="mx-auto flex h-14 max-w-[1400px] items-center gap-6 px-6">
          <div className="flex items-center gap-2 font-extrabold tracking-tight">
            <ShieldCheck className="h-6 w-6 text-emerald-400" />
            <span>Gate A</span><span className="font-medium text-slate-400">· AI Agentic Workflow</span>
          </div>
          <nav className="flex h-full items-stretch gap-1">
            {TABS.map(({ id, label, icon: Icon }) => (
              <button key={id} onClick={() => setTab(id)}
                className={`flex items-center gap-2 border-b-2 px-3 text-sm font-semibold ${tab === id ? "border-emerald-400 text-white" : "border-transparent text-slate-300 hover:text-white"}`}>
                <Icon className="h-4 w-4" />{label}
              </button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-4 text-sm">
            {api && (
              <button onClick={FORCE_MOCK ? undefined : toggleMode} title={FORCE_MOCK ? "VITE_MOCK=1" : "Toggle Live API / Demo mode"}
                className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${api.mode === "live" ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-400/20 text-amber-300"}`}>
                {api.mode === "live" ? <Wifi className="h-3.5 w-3.5" /> : <FlaskConical className="h-3.5 w-3.5" />}
                {api.mode === "live" ? "Live API" : "Demo mode"}
              </button>
            )}
            <Bell className="h-4 w-4 text-slate-300" />
            <div className="text-right leading-tight">
              <div className="font-semibold">Operator</div>
              <div className="text-[11px] text-slate-400">operator@example.com</div>
            </div>
          </div>
        </div>
      </header>
      {api?.mode === "mock" && (
        <div className="bg-amber-50 px-6 py-1.5 text-center text-xs font-medium text-amber-800">
          Demo / Mock mode - EXAMPLE data only, no backend required. Start the stack (docker compose up) and click "Demo mode" to switch to the live API.
        </div>
      )}
      <main className="mx-auto max-w-[1400px] px-6 py-6">
        {!api ? <div className="p-10 text-center text-slate-500">Connecting...</div>
          : tab === "workbench" ? <Workbench key={api.mode} api={api} notify={notify} />
          : <Suppliers key={api.mode} api={api} notify={notify} />}
      </main>
      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
