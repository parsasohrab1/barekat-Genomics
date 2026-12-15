import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Users, FlaskConical, GitBranch, FileText, Dna, Pill, RefreshCw, Search } from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, CartesianGrid, XAxis, YAxis, Tooltip, Legend } from "recharts";
import { getDashboardAnalytics, type DashboardAnalytics } from "../lib/api";
import { formatDateTime } from "../lib/format";

type Days = 7 | 30 | 90;
export default function DashboardPage() {
  const [days, setDays] = useState<Days>(30);
  const [input, setInput] = useState("");
  const [search, setSearch] = useState("");
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [auto, setAuto] = useState(true);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(input.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [input]);

  useEffect(() => {
    let active = true;
    setBusy(true);
    getDashboardAnalytics(days, search).then(result => {
      if (active) { setData(result); setError(""); }
    }).catch(() => {
      if (active) { setData(null); setError("Unable to load analytics. Please retry."); }
    }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [days, search, revision]);

  const refresh = useCallback(() => setRevision(r => r + 1), []);
  useEffect(() => {
    if (!auto) return;
    const timer = window.setInterval(refresh, 30000);
    return () => window.clearInterval(timer);
  }, [auto, refresh]);

  const cards = [
    { label: "Patients", value: data?.counts.total_patients, icon: Users, path: "/patients" },
    { label: "Samples", value: data?.counts.total_samples, icon: FlaskConical, path: "/samples" },
    { label: "Active pipelines", value: data?.counts.active_pipelines, icon: GitBranch, path: "/pipeline" },
    { label: "Completed reports", value: data?.counts.completed_reports, icon: FileText, path: "/reports" },
    { label: "Variants", value: data?.counts.variants_detected, icon: Dna, path: "/variants" },
    { label: "Drug recommendations", value: data?.counts.drug_recommendations, icon: Pill, path: "/reports" },
  ];
  return <div className="space-y-6">
    <section className="flex flex-wrap items-center justify-between gap-4">
      <div><p className="text-xs font-semibold uppercase tracking-widest text-cyan-700">MYGEN analytics</p>
        <h1 className="mt-1 text-2xl font-bold text-slate-800">Genomics dashboard</h1>
        <p className="text-sm text-slate-500">Daily activity in UTC · selected time range</p></div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="text-sm text-slate-600">Time range
          <select className="ml-2 rounded-lg border border-slate-200 bg-white p-2" value={days}
            onChange={e => setDays(Number(e.target.value) as Days)}>
            <option value={7}>7 days</option><option value={30}>30 days</option><option value={90}>90 days</option>
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={auto}
          onChange={e => setAuto(e.target.checked)} /> Auto refresh</label>
        <button className="btn-primary flex items-center gap-2" onClick={refresh} disabled={busy}>
          <RefreshCw size={16} className={busy ? "animate-spin" : ""} /> Refresh
        </button>
      </div>
    </section>
    {error && <div role="alert" className="rounded-lg bg-amber-50 p-3 text-amber-800">{error}</div>}
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6" aria-label="Period statistics">
      {cards.map(({ label, value, icon: Icon, path }) => <Link key={label} to={path} className="stat-card hover:shadow-md">
        <div className="flex items-start justify-between gap-2">
          <div><p className="text-sm text-slate-500">{label}</p>
          <p className="mt-1 text-2xl font-bold text-slate-800">{value === undefined ? "—" : value.toLocaleString()}</p></div>
          <span className="rounded-xl bg-cyan-600 p-3 text-white"><Icon size={20} /></span>
        </div></Link>)}
    </section>
    <section className="stat-card">
      <h2 className="text-base font-semibold text-slate-800">Daily activity</h2>
      <p className="mb-4 text-sm text-slate-500">Samples, reports and pipeline jobs created per day</p>
      {data && <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data.series}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="date" tickFormatter={v => String(v).slice(5)} tick={{ fontSize: 11 }} minTickGap={24} />
          <YAxis allowDecimals={false} /><Tooltip /><Legend />
          <Bar dataKey="samples" name="Samples" fill="#0891b2" />
          <Bar dataKey="reports" name="Reports" fill="#6366f1" />
          <Bar dataKey="jobs" name="Jobs" fill="#10b981" />
        </BarChart>
      </ResponsiveContainer>}
    </section>
    <section className="stat-card">
      <h2 className="text-base font-semibold text-slate-800">Pipeline status</h2>
      <div className="mt-3 flex flex-wrap gap-3">
        {data?.pipeline_status.length ? data.pipeline_status.map(s =>
          <span key={s.status} className="rounded-full bg-slate-100 px-3 py-1 text-sm">{s.status} · {s.count}</span>
        ) : <p className="text-sm text-slate-500">No jobs in this period.</p>}
      </div>
    </section>
    <section className="stat-card">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-slate-800">Activity search</h2>
        <label className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2">
          <Search size={16} className="text-slate-400" />
          <input className="outline-none" value={input} maxLength={100} onChange={e => setInput(e.target.value)}
            placeholder="Search label or status" aria-label="Search activity" />
        </label>
      </div>
      {busy && <p className="text-sm text-slate-500">Loading…</p>}
      {!busy && data?.activity.length === 0 && <p className="text-sm text-slate-500">No matching activity.</p>}
      <div className="space-y-2">{data?.activity.map(a => <Link key={a.kind + a.id}
        to={a.kind === "report" ? `/reports/${a.id}` : "/pipeline"}
        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 px-4 py-3 hover:bg-slate-50">
        <span className="font-medium text-slate-800">{a.title}</span>
        <span className="flex gap-3 text-xs text-slate-500"><span>{a.status}</span>{formatDateTime(a.date)}</span>
      </Link>)}</div>
    </section>
  </div>;
}
