import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Users, FlaskConical, GitBranch, FileText, Dna, Pill, RefreshCw, Clock } from "lucide-react";
import { getDashboardStats, getPipelineJobs, getReports } from "../lib/api";
import { formatDateTime, jobStatusLabel, stageLabel } from "../lib/format";
import type { DashboardStats, PipelineJob, Report } from "../lib/types";

type Activity = { id: string; kind: "pipeline" | "report"; title: string; detail: string; status: string; date: string };
const filters = ["all", "pipeline", "report"] as const;

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [jobs, setJobs] = useState<PipelineJob[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [filter, setFilter] = useState<(typeof filters)[number]>("all");
  const [auto, setAuto] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [updated, setUpdated] = useState<Date | null>(null);
  const pending = useRef(false);
  const mounted = useRef(false);

  const refresh = useCallback(async () => {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    try {
      const [s, j, r] = await Promise.all([getDashboardStats(), getPipelineJobs(), getReports()]);
      if (!mounted.current) return;
      setStats(s); setJobs(j); setReports(r);
      setUpdated(new Date()); setError("");
    } catch {
      if (mounted.current) setError("Could not refresh dashboard data. Previously loaded values are retained.");
    } finally {
      pending.current = false;
      if (mounted.current) setBusy(false);
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    void refresh();
    return () => { mounted.current = false; };
  }, [refresh]);
  useEffect(() => {
    if (!auto) return;
    const timer = window.setInterval(() => { void refresh(); }, 30000);
    return () => window.clearInterval(timer);
  }, [auto, refresh]);

  const activity: Activity[] = [
    ...jobs.map(j => ({ id: j.id, kind: "pipeline" as const, title: `Pipeline ${j.sample_label ?? j.id.slice(0, 8)}`,
      detail: stageLabel[j.stage] ?? j.stage, status: j.status, date: j.created_at })),
    ...reports.map(r => ({ id: r.id, kind: "report" as const, title: `Report ${r.report_type}`,
      detail: r.summary ?? "Report record", status: r.status, date: r.created_at })),
  ].sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
  const visible = activity.filter(a => filter === "all" || a.kind === filter).slice(0, 12);
  const cards = [
    { label: "Patients", value: stats?.total_patients, icon: Users, path: "/patients", color: "bg-cyan-600" },
    { label: "Samples", value: stats?.total_samples, icon: FlaskConical, path: "/samples", color: "bg-indigo-500" },
    { label: "Active pipelines", value: stats?.active_pipelines, icon: GitBranch, path: "/pipeline", color: "bg-violet-500" },
    { label: "Completed reports", value: stats?.completed_reports, icon: FileText, path: "/reports", color: "bg-emerald-500" },
    { label: "Variants", value: stats?.variants_detected, icon: Dna, path: "/variants", color: "bg-rose-500" },
    { label: "Drug recommendations", value: stats?.drug_recommendations, icon: Pill, path: "/reports", color: "bg-amber-500" },
  ];
  const counts = jobs.reduce<Record<string, number>>((acc, j) => {
    acc[j.status] = (acc[j.status] ?? 0) + 1; return acc;
  }, {});
  const colors: Record<string, string> = { completed: "bg-emerald-500", running: "bg-cyan-500", pending: "bg-amber-500", failed: "bg-rose-500" };

  return <div className="space-y-6">
    <section className="flex flex-wrap items-center justify-between gap-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-cyan-700">Workspace overview</p>
        <h1 className="mt-1 text-2xl font-bold text-slate-800">Genomics dashboard</h1>
        <p className="mt-1 flex items-center gap-2 text-sm text-slate-500"><Clock size={15} />
          {updated ? `Updated ${updated.toLocaleTimeString()}` : "Waiting for data"}</p>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={auto} onChange={e => setAuto(e.target.checked)} /> Auto refresh
        </label>
        <button className="btn-primary flex items-center gap-2" onClick={() => void refresh()} disabled={busy}>
          <RefreshCw size={16} className={busy ? "animate-spin" : ""} /> {busy ? "Refreshing" : "Refresh"}
        </button>
      </div>
    </section>
    {error && <div role="alert" className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{error}</div>}
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6" aria-label="Workspace statistics">
      {cards.map(({ label, value, icon: Icon, path, color }) =>
        <Link key={label} to={path} className="stat-card transition hover:shadow-md focus-visible:ring-2 focus-visible:ring-cyan-600">
          <div className="flex items-start justify-between gap-2">
            <div><p className="text-sm text-slate-500">{label}</p>
            <p className="mt-1 text-2xl font-bold text-slate-800">{value === undefined ? "—" : value.toLocaleString()}</p></div>
            <div className={`rounded-xl p-3 text-white ${color}`}><Icon size={20} /></div>
          </div>
        </Link>)}
    </section>
    <section className="stat-card">
      <h2 className="text-base font-semibold text-slate-800">Pipeline status</h2>
      <p className="mt-1 text-sm text-slate-500">Distribution of the loaded pipeline jobs</p>
      {jobs.length === 0 ? <p className="mt-4 text-sm text-slate-500">No pipeline jobs available.</p> : <>
        <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-slate-100" aria-label="Pipeline status distribution">
          {Object.entries(counts).map(([status, count]) => <div key={status} className={colors[status] ?? "bg-slate-400"}
            style={{ width: `${100 * count / jobs.length}%` }} />)}
        </div>
        <div className="mt-3 flex flex-wrap gap-4 text-sm text-slate-600">
          {Object.entries(counts).map(([status, count]) => <span key={status} className="flex items-center gap-2">
            <span className={`h-2.5 w-2.5 rounded-full ${colors[status] ?? "bg-slate-400"}`} />
            {jobStatusLabel[status] ?? status} · {count}</span>)}
        </div>
      </>}
    </section>
    <section className="stat-card">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-slate-800">Recent activity</h2>
        <div className="flex gap-1 rounded-lg bg-slate-100 p-1" aria-label="Filter activity">
          {filters.map(f => <button key={f} onClick={() => setFilter(f)} aria-pressed={filter === f}
            className={`rounded-md px-3 py-1.5 text-sm capitalize ${filter === f ? "bg-white font-semibold text-cyan-800 shadow-sm" : "text-slate-600"}`}>{f}</button>)}
        </div>
      </div>
      {visible.length === 0 ? <p className="text-sm text-slate-500">No matching activity.</p> :
        <div className="space-y-2">{visible.map(a => <Link key={a.kind + a.id}
          to={a.kind === "report" ? `/reports/${a.id}` : "/pipeline"}
          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 px-4 py-3 hover:bg-slate-50">
          <div><p className="text-sm font-medium text-slate-800">{a.title}</p>
            <p className="text-xs text-slate-500">{a.detail}</p></div>
          <div className="flex items-center gap-3 text-xs text-slate-500">
            <span className="rounded-full bg-slate-100 px-3 py-1">{a.status}</span>{formatDateTime(a.date)}
          </div>
        </Link>)}</div>}
    </section>
  </div>;
}
