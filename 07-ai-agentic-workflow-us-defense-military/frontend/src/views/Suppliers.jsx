import { useEffect, useState } from "react";
import { Building2, ShieldCheck, Crosshair, Users, Plus, ArrowLeft } from "lucide-react";
import { Badge } from "../components/ui";

const CERTS = ["ISO 9001", "AS9100", "TS16949", "ITAR registered", "CMMC Level 2"];
const CAPABILITIES = [
  { code: "AMPV", name: "Armored Multi-Purpose Vehicle" },
  { code: "MRAP", name: "Mine-Resistant Ambush Protected vehicle" },
  { code: "MLRS", name: "Multiple Launch Rocket System" },
  { code: "Bradley", name: "Bradley Fighting Vehicle" },
  { code: "HIMARS", name: "High-Mobility Artillery Rocket System" },
];
const CONTACTS = [
  { first: "Alex", last: "Example", email: "po.manager@example.com", position: "PO Manager", phone: "555-0100", primary: "Yes", rfq: "Yes", po: "Yes" },
  { first: "Jordan", last: "Sample", email: "rfq.manager@example.com", position: "RFQ Manager", phone: "555-0101", primary: "No", rfq: "Yes", po: "No" },
  { first: "Taylor", last: "Demo", email: "quality@example.com", position: "Quality Lead", phone: "555-0102", primary: "No", rfq: "No", po: "No" },
];

function Info({ label, value }) {
  return <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"><div className="label">{label}</div><div className="text-sm font-semibold text-slate-800">{value}</div></div>;
}

export default function Suppliers({ api, notify }) {
  const [list, setList] = useState([]);
  const [certs, setCerts] = useState(["ISO 9001", "AS9100"]);
  const [caps, setCaps] = useState(["AMPV", "MRAP", "Bradley", "HIMARS"]);
  const [form, setForm] = useState({ name: "Example Armor Systems Inc", cage: "0EXM9", on_time_delivery_pct: 91 });
  const load = () => api.suppliers().then(setList).catch((e) => notify(e.message, "error"));
  useEffect(() => { load(); }, [api]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggle = (arr, set, v) => set(arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v]);
  const register = async () => {
    try {
      await api.addSupplier({ ...form, on_time_delivery_pct: Number(form.on_time_delivery_pct) || null,
        notes: `EXAMPLE · certs: ${certs.join(", ")} · capabilities: ${caps.join(", ")}` });
      notify(`${form.name} onboarded to the supplier bench.`);
      load();
    } catch (e) { notify(e.message, "error"); }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <ArrowLeft className="h-5 w-5 text-slate-500" />
        <h1 className="text-2xl font-extrabold text-slate-900">Supplier Registration &amp; Capabilities</h1>
        <Badge tone="amber">Draft</Badge>
        <span className="ml-auto text-xs text-slate-500">Suppliers on bench are matched against every Client Requirement by the Digital Prospectus agent.</span>
      </div>
      <div className="grid gap-5 lg:grid-cols-3">
        <div className="card p-5">
          <h3 className="mb-3 flex items-center gap-2 font-bold text-slate-800"><Building2 className="h-4 w-4" />Company Information</h3>
          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2"><div className="label">Company name *</div><input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
            <div><div className="label">CAGE</div><input className="input" value={form.cage} onChange={(e) => setForm({ ...form, cage: e.target.value })} /></div>
            <div><div className="label">On-time delivery %</div><input className="input" value={form.on_time_delivery_pct} onChange={(e) => setForm({ ...form, on_time_delivery_pct: e.target.value })} /></div>
            <Info label="UEI No." value="EXAMPLEUEI01" />
            <Info label="Category" value="Small Business" />
            <Info label="Year of foundation" value="2009" />
            <Info label="Website" value="supplier.example.com" />
          </div>
        </div>
        <div className="card p-5">
          <h3 className="mb-3 flex items-center gap-2 font-bold text-slate-800"><ShieldCheck className="h-4 w-4" />Certifications &amp; Compliance</h3>
          <p className="mb-2 text-sm text-slate-600">Relevant certifications (check all that apply)</p>
          <div className="flex flex-wrap gap-3">
            {CERTS.map((c) => (
              <label key={c} className="flex items-center gap-1.5 text-sm"><input type="checkbox" className="accent-emerald-600" checked={certs.includes(c)} onChange={() => toggle(certs, setCerts, c)} />{c}</label>
            ))}
          </div>
          <div className="mt-5 rounded-lg border border-slate-200 p-3 text-sm">
            <div className="mb-2 text-slate-600">Complies with local labor laws and safety regulations?</div>
            <div className="flex gap-4"><label><input type="radio" name="labor" defaultChecked className="accent-emerald-600" /> Yes</label><label><input type="radio" name="labor" /> No</label></div>
          </div>
          <div className="mt-3 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">CUI / ITAR: registration stores identifiers and capability codes only - no technical data.</div>
        </div>
        <div className="card p-5">
          <h3 className="mb-3 flex items-center gap-2 font-bold text-slate-800"><Crosshair className="h-4 w-4" />Defense Capabilities</h3>
          <div className="space-y-2">
            {CAPABILITIES.map(({ code, name }) => (
              <label key={code} className={`flex cursor-pointer items-center justify-between rounded-lg border px-3 py-2 text-sm ${caps.includes(code) ? "border-emerald-400 bg-emerald-50" : "border-slate-200"}`}>
                <span><b>{code}</b> <span className="text-slate-500">· {name}</span></span>
                <input type="checkbox" className="accent-emerald-600" checked={caps.includes(code)} onChange={() => toggle(caps, setCaps, code)} />
              </label>
            ))}
          </div>
          <div className="mt-3 text-xs text-slate-500">Primary NAICS: 336992 · Military Armored Vehicle, Tank &amp; Tank Component Mfg (EXAMPLE)</div>
          <button className="btn-emerald mt-4 w-full justify-center" onClick={register}><Plus className="h-4 w-4" />Onboard supplier to bench</button>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-3 flex items-center gap-2 font-bold text-slate-800"><Users className="h-4 w-4" />Registration Details · Contact Information</h3>
        <table className="w-full overflow-hidden rounded-lg">
          <thead><tr>{["First name", "Last name", "Email", "Position", "Phone", "Primary", "Send RFQ", "PO CC"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>{CONTACTS.map((c) => (
            <tr key={c.email}>{[c.first, c.last, c.email, c.position, c.phone, c.primary, c.rfq, c.po].map((v, i) => <td key={i} className="td">{v}</td>)}</tr>
          ))}</tbody>
        </table>
      </div>

      <div className="card p-5">
        <h3 className="mb-3 font-bold text-slate-800">Suppliers on bench ({list.length}) <span className="text-xs font-normal text-slate-500">· GET /api/suppliers</span></h3>
        <table className="w-full">
          <thead><tr>{["Supplier", "CAGE", "Status", "On-time delivery", "Notes"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>{list.map((s) => (
            <tr key={s.id}>
              <td className="td font-semibold">{s.name}</td><td className="td">{s.cage}</td>
              <td className="td"><Badge tone={s.status === "active" ? "emerald" : "slate"}>{s.status}</Badge></td>
              <td className="td">{s.on_time_delivery_pct != null ? `${Number(s.on_time_delivery_pct)}%` : "—"}</td>
              <td className="td text-xs text-slate-500">{s.notes}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
}
