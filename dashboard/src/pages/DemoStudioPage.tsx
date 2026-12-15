import { useEffect, useState } from "react";
import { CheckCircle2, Circle, Play, RotateCcw, Pause, ShieldCheck } from "lucide-react";

const scenarios = [
  { id: "standard", title: "Standard review", description: "A successful simulated run with a review step.", quality: "Passed", events: 24 },
  { id: "review", title: "Review required", description: "A simulated quality warning requires human review.", quality: "Review required", events: 18 },
  { id: "interrupted", title: "Interrupted run", description: "A simulated interruption stops the run before reporting.", quality: "Interrupted", events: 9 },
] as const;
const stages = ["Prepare example", "Simulate processing", "Check quality", "Build example report", "Human review"];
type Run = { scenario: string; step: number; status: "idle" | "running" | "paused" | "review" | "approved" | "failed" };
const initial = (scenario = "standard"): Run => ({ scenario, step: 0, status: "idle" });

export default function DemoStudioPage() {
  const [run, setRun] = useState<Run>(initial);
  const [results, setResults] = useState<Record<string, string>>({});
  const scenario = scenarios.find(s => s.id === run.scenario) ?? scenarios[0];

  useEffect(() => {
    if (run.status !== "running") return;
    const timer = window.setTimeout(() => {
      setRun(current => {
        if (current.status !== "running") return current;
        const next = current.step + 1;
        if (current.scenario === "interrupted" && next === 3)
          return { ...current, step: next, status: "failed" };
        if (next === 4) return { ...current, step: next, status: "review" };
        return { ...current, step: next };
      });
    }, 850);
    return () => window.clearTimeout(timer);
  }, [run.status, run.step]);

  useEffect(() => {
    if (run.status === "failed" || run.status === "review" || run.status === "approved")
      setResults(previous => ({ ...previous, [run.scenario]: run.status }));
  }, [run.status, run.scenario]);

  function start() {
    setRun(current => current.status === "paused" ? { ...current, status: "running" }
      : { ...initial(current.scenario), status: "running" });
  }
  function approve() {
    setRun(current => current.status === "review" ? { ...current, step: 5, status: "approved" } : current);
  }
  return <div className="space-y-6">
    <section>
      <p className="text-xs font-semibold uppercase tracking-widest text-cyan-700">MYGEN presentation tools</p>
      <h1 className="mt-1 text-2xl font-bold text-slate-800">Demo Studio</h1>
      <p className="mt-2 text-sm text-slate-600">Explore a guided simulation using fictional records only. No clinical processing takes place.</p>
    </section>
    <div className="grid gap-3 md:grid-cols-3">
      {scenarios.map(s => <button key={s.id} disabled={run.status === "running"} onClick={() => setRun(initial(s.id))}
        aria-pressed={run.scenario === s.id}
        className={`rounded-xl border p-4 text-left ${run.scenario === s.id ? "border-cyan-600 bg-cyan-50" : "border-slate-200 bg-white"}`}>
        <p className="font-semibold text-slate-800">{s.title}</p>
        <p className="mt-1 text-sm text-slate-600">{s.description}</p>
      </button>)}
    </div>
    <section className="stat-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="font-semibold text-slate-800">Simulation progress</h2>
          <p className="text-sm text-slate-500" aria-live="polite">Status · {run.status}</p></div>
        <div className="flex flex-wrap gap-2">
          {run.status === "running" ?
            <button className="btn-primary flex items-center gap-2" onClick={() => setRun(c => ({ ...c, status: "paused" }))}><Pause size={16}/> Pause</button> :
            <button className="btn-primary flex items-center gap-2" onClick={start}><Play size={16}/> {run.status === "paused" ? "Resume" : "Run simulation"}</button>}
          <button className="rounded-lg border border-slate-200 px-3 py-2 text-sm" onClick={() => setRun(initial(run.scenario))}><RotateCcw size={16} className="inline"/> Reset</button>
        </div>
      </div>
      <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100" role="progressbar"
        aria-valuemin={0} aria-valuemax={5} aria-valuenow={run.step}>
        <div className="h-full bg-cyan-600 transition-all" style={{ width: `${run.step * 20}%` }} />
      </div>
      <ol className="mt-4 space-y-3">
        {stages.map((stage, i) => <li key={stage} className="flex items-center gap-3 text-sm text-slate-700">
          {i < run.step ? <CheckCircle2 size={18} className="text-emerald-600"/> : <Circle size={18} className="text-slate-300"/>}
          {stage}
        </li>)}
      </ol>
      {run.status === "failed" && <p role="status" className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-800">Simulated interruption. Reset or run again to replay.</p>}
    </section>
    {(run.status === "review" || run.status === "approved") && <section className="stat-card">
      <h2 className="flex items-center gap-2 font-semibold text-slate-800"><ShieldCheck size={18}/> Example report</h2>
      <p className="mt-2 text-sm text-slate-600">DEMO-001 · {scenario.title} · Quality: {scenario.quality}</p>
      <p className="mt-1 text-sm text-slate-500">Illustrative event count: {scenario.events}. No patient findings or treatment guidance.</p>
      {run.status === "review" ? <button className="btn-primary mt-4" onClick={approve}>Approve demo report</button> :
        <p className="mt-3 text-sm font-medium text-emerald-700">Demo approval recorded in this session.</p>}
    </section>}
    <section className="stat-card">
      <div className="flex items-center justify-between gap-3"><h2 className="font-semibold text-slate-800">Scenario results</h2>
        <button className="text-sm text-cyan-700" onClick={() => { setResults({}); setRun(initial()); }}>Clear session</button></div>
      {Object.keys(results).length === 0 ? <p className="mt-2 text-sm text-slate-500">Run a scenario to compare outcomes here.</p> :
        <ul className="mt-3 space-y-2">{scenarios.filter(s => results[s.id]).map(s =>
          <li key={s.id} className="flex justify-between rounded-lg bg-slate-50 p-3 text-sm">
            <span>{s.title}</span><span className="text-slate-600">{results[s.id]}</span>
          </li>)}</ul>}
    </section>
  </div>;
}
