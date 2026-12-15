import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Users, FlaskConical, GitBranch, FileText, Dna, Pill, RefreshCw, Search, Activity, ArrowUpRight, ListFilter } from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, CartesianGrid, XAxis, YAxis, Tooltip, Legend, PieChart, Pie, Cell } from "recharts";
import { getDashboardAnalytics, type DashboardAnalytics } from "../lib/api";
import { useLocale, type MessageKey } from "../context/LocaleContext";
import HelixArtwork from "../components/HelixArtwork";

type Days = 7 | 30 | 90;
const colors = ["#0f9f92", "#6474dc", "#e7a544", "#dc6476"];
export default function DashboardPage() {
  const {locale,t} = useLocale();
  const [days,setDays] = useState<Days>(30);
  const [input,setInput] = useState("");
  const [search,setSearch] = useState("");
  const [data,setData] = useState<DashboardAnalytics|null>(null);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState(false);
  const [auto,setAuto] = useState(true);
  const [revision,setRevision] = useState(0);
  useEffect(() => {
    const timer=window.setTimeout(() => setSearch(input.trim()),300);
    return () => window.clearTimeout(timer);
  },[input]);
  useEffect(() => {
    let active=true;setBusy(true);
    getDashboardAnalytics(days,search).then(result => {
      if(active){setData(result);setError(false);}
    }).catch(() => {if(active){setData(null);setError(true);}})
      .finally(() => {if(active)setBusy(false);});
    return () => {active=false;};
  },[days,search,revision]);
  const refresh=useCallback(() => setRevision(r => r+1),[]);
  useEffect(() => {
    if(!auto)return;
    const timer=window.setInterval(refresh,30000);
    return () => window.clearInterval(timer);
  },[auto,refresh]);
  const number=(n: number) => n.toLocaleString(locale === "fa" ? "fa-IR" : "en-US");
  const statusLabel=(s: string) => {
    const keys: Record<string,MessageKey>={completed:"completedStatus",pending:"pendingStatus",running:"runningStatus",failed:"failedStatus"};
    return keys[s] ? t(keys[s]) : s;
  };
  const cards=[
    {label:"patients",value:data?.counts.total_patients,icon:Users,path:"/patients",tone:"teal"},
    {label:"samples",value:data?.counts.total_samples,icon:FlaskConical,path:"/samples",tone:"blue"},
    {label:"active",value:data?.counts.active_pipelines,icon:GitBranch,path:"/pipeline",tone:"violet"},
    {label:"completed",value:data?.counts.completed_reports,icon:FileText,path:"/reports",tone:"teal"},
    {label:"variants",value:data?.counts.variants_detected,icon:Dna,path:"/variants",tone:"blue"},
    {label:"recommendations",value:data?.counts.drug_recommendations,icon:Pill,path:"/reports",tone:"violet"},
  ] as const;
  const status=data?.pipeline_status || [];
  const total=status.reduce((n,s)=>n+s.count,0);
  return <div className="dashboard-stack">
    <section className="overview-hero">
      <div className="hero-grid" aria-hidden="true"/>
      <div className="hero-copy">
        <div className="hero-eyebrow"><Activity size={15}/><span>MYGEN · {t("analytics")}</span></div>
        <h1>{t("heroTitle")}</h1>
        {document.querySelector('meta[name="mygen-demo"]') && <span className="demo-badge">{t("demoData")}</span>}
        <p>{t("heroSubtitle")}</p>
      </div>
      <HelixArtwork/>
    </section>
    <section className="dashboard-toolbar" aria-label={t("selected")}>
      <div className="section-label"><span className="section-icon"><ListFilter size={17}/></span><strong>{t("overview")}</strong></div>
      <div className="toolbar-actions">
        <label className="period-control"><span>{t("period")}</span>
          <select value={days} onChange={e=>setDays(Number(e.target.value) as Days)}>
            <option value={7}>{t("days7")}</option><option value={30}>{t("days30")}</option><option value={90}>{t("days90")}</option>
          </select>
        </label>
        <label className="auto-control"><input type="checkbox" checked={auto} onChange={e=>setAuto(e.target.checked)}/>{t("auto")}</label>
        <button className="primary-action" onClick={refresh} disabled={busy}><RefreshCw size={16} className={busy?"spin":""}/>{t("refresh")}</button>
      </div>
    </section>
    {error && <div role="alert" className="error-banner">{t("loadError")}</div>}
    <section className="metrics-grid" aria-label={t("overview")} aria-busy={busy}>
      {cards.map(({label,value,icon:Icon,path,tone})=><Link className={`metric-card tone-${tone}`} to={path} key={label}>
        <div className="metric-top"><span className="metric-icon"><Icon size={20} strokeWidth={1.8}/></span><ArrowUpRight className="metric-arrow" size={16}/></div>
        <strong className="metric-value">{value===undefined?"—":number(value)}</strong>
        <span className="metric-label">{t(label)}</span>
      </Link>)}
    </section>
    <div className="analytics-grid">
      <section className="panel chart-panel">
        <div className="panel-heading"><div><h2>{t("activity")}</h2><p>{t("activityDesc")}</p></div><span className="panel-symbol"><Activity size={18}/></span></div>
        <div className="chart-area" dir="ltr">
          {data ? <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.series} margin={{top:12,right:8,left:-25,bottom:0}} barGap={2}>
              <CartesianGrid vertical={false} stroke="#e5edf1" strokeDasharray="3 4"/>
              <XAxis dataKey="date" tickFormatter={v=>String(v).slice(5)} tick={{fontSize:11,fill:"#64748b"}} axisLine={false} tickLine={false} minTickGap={22}/>
              <YAxis allowDecimals={false} tick={{fontSize:11,fill:"#64748b"}} axisLine={false} tickLine={false}/>
              <Tooltip contentStyle={{borderRadius:12,border:"1px solid #dce7eb"}}/>
              <Legend wrapperStyle={{fontSize:12,paddingTop:12}}/>
              <Bar dataKey="samples" name={t("samples")} fill="#0f9f92" radius={[4,4,0,0]} maxBarSize={18}/>
              <Bar dataKey="reports" name={t("reports")} fill="#6474dc" radius={[4,4,0,0]} maxBarSize={18}/>
              <Bar dataKey="jobs" name={t("jobs")} fill="#5aa8dc" radius={[4,4,0,0]} maxBarSize={18}/>
            </BarChart>
          </ResponsiveContainer> : <p className="empty-chart">{busy?t("loading"):t("noData")}</p>}
        </div>
      </section>
      <section className="panel status-panel">
        <div className="panel-heading"><div><h2>{t("status")}</h2><p>{t("statusDesc")}</p></div></div>
        {total ? <>
          <div className="donut-wrap" dir="ltr">
            <ResponsiveContainer width="100%" height={165}>
              <PieChart><Pie data={status} dataKey="count" nameKey="status" innerRadius={53} outerRadius={73} paddingAngle={3} stroke="none">
                {status.map((s,i)=><Cell key={s.status} fill={colors[i%colors.length]}/>)}
              </Pie><Tooltip formatter={(v,n)=>[v,statusLabel(String(n))]}/></PieChart>
            </ResponsiveContainer>
            <div className="donut-center"><strong>{number(total)}</strong><small>{t("total")}</small></div>
          </div>
          <div className="status-list">{status.map((s,i)=><div key={s.status}>
            <span className="status-dot" style={{background:colors[i%colors.length]}}/><span>{statusLabel(s.status)}</span><strong>{number(s.count)}</strong>
          </div>)}</div>
        </> : <p className="empty-chart">{busy?t("loading"):t("noData")}</p>}
      </section>
    </div>
    <section className="panel activity-panel">
      <div className="panel-heading activity-heading"><div><h2>{t("recent")}</h2><p>{t("selected")}</p></div>
        <label className="search-control"><Search size={17}/><input value={input} onChange={e=>setInput(e.target.value)} maxLength={100}
          placeholder={t("search")} aria-label={t("search")}/></label>
      </div>
      {busy && <p className="empty-chart" role="status">{t("loading")}</p>}
      {!busy && !data?.activity.length && <p className="empty-chart">{t("noData")}</p>}
      <div className="activity-list">{data?.activity.map(a=><Link key={a.kind+a.id}
        to={a.kind==="report"?`/reports/${a.id}`:"/pipeline"} className="activity-row">
        <span className="activity-icon">{a.kind==="report"?<FileText size={17}/>:<GitBranch size={17}/>}</span>
        <strong dir="auto">{a.title}</strong><span className="activity-status">{statusLabel(a.status)}</span>
        <time dateTime={a.date}>{new Date(a.date).toLocaleString(locale==="fa"?"fa-IR":"en-US")}</time>
      </Link>)}</div>
    </section>
  </div>;
}
