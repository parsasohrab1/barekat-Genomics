// Public read-only synthetic demo. Never connect this API to clinical tables.
async function supabaseApi(req, env) {
  const u = new URL(req.url), path = u.pathname;
  const fail = (message, status) => json({detail: message}, status);
  let origin;
  try { origin = new URL(env.MYGEN_SUPABASE_URL); } catch { return fail("Invalid database configuration",503); }
  if (origin.protocol !== "https:" || !/^[a-z0-9]+\.supabase\.co$/.test(origin.hostname) ||
      origin.username || origin.password || origin.port || origin.pathname !== "/" || origin.search ||
      origin.hash || !env.MYGEN_SUPABASE_KEY) return fail("Invalid database configuration",503);
  if (path === "/api/v1/auth/login" && req.method === "POST") {
    const form = new URLSearchParams(await req.text());
    if (form.get("username") !== "admin@mygen.local" || form.get("password") !== "admin123")
      return fail("Use the public demo credentials",401);
    return json({access_token:"public-demo",token_type:"bearer",user});
  }
  if (path !== "/api/v1/health") {
    if (req.headers.get("authorization") !== "Bearer public-demo") return fail("Demo sign-in required",401);
    if (req.method !== "GET") return fail("Read-only demo",403);
    if (path === "/api/v1/auth/me") return json(user);
  } else if (req.method !== "GET") return fail("Method not allowed",405);
  const known = ["/api/v1/health","/api/v1/dashboard/analytics","/api/v1/dashboard/stats",
    "/api/v1/patients/","/api/v1/samples/","/api/v1/pipeline/jobs","/api/v1/reports/",
    "/api/v1/variants/","/api/v1/audit/logs"];
  if (!known.includes(path) && !/^\/api\/v1\/reports\/[0-9a-f-]{36}$/.test(path))
    return fail("Feature unavailable in this demo",404);
  let stage="prepare";
  try {
    const target = new URL("/rest/v1/mygen_demo_records",origin);
    target.search = "?select=id,kind,parent_id,label,status,created_at&order=created_at.desc&limit=1000";
    stage="fetch";
    const res = await fetch(target.toString(),{headers:{apikey:env.MYGEN_SUPABASE_KEY,Accept:"application/json"},
      redirect:"manual",signal:AbortSignal.timeout(10000)});
    if (!res.ok) return path === "/api/v1/health" ? json({status:"unavailable",upstream_status:res.status},503) : fail("Demo database unavailable",503);
    stage="parse";
    const rows = await res.json();
    if (!Array.isArray(rows)) return fail("Demo database unavailable",503);
    if (path === "/api/v1/health") return json({status:"healthy",mode:"supabase-demo",read_only:true,clinical_processing:false});
    const group = kind => rows.filter(r=>r.kind===kind);
    const patients = group("patient").map(r=>({id:r.id,external_id:r.label,age:null,gender:null,created_at:r.created_at}));
    const samples = group("sample").map(r=>({id:r.id,patient_id:r.parent_id,patient_external_id:r.label,
      sample_id:r.label,file_type:"VCF",status:r.status,genome_build:"GRCh38",created_at:r.created_at}));
    const jobs = group("pipeline").map(r=>({id:r.id,sample_id:r.parent_id,sample_label:r.label,
      module:"demo",stage:r.status,status:r.status,created_at:r.created_at}));
    const reports = group("report").map(r=>({id:r.id,patient_id:r.parent_id,report_type:"demo",status:r.status,
      summary:"Synthetic demonstration record",drug_recommendations:[],created_at:r.created_at,
      clinical_content:{schema_version:"1.0",executive_summary:["Synthetic demonstration record. No clinical findings."],
        high_priority_variants:[],drug_recommendations:[],drug_interactions:[],
        run_provenance:{pipeline_mode:"simulated",rules_version:"demo",references:[{name:"Synthetic fixture",version:"demo-v1",verified:false}]}}}));
    if (path === "/api/v1/patients/") return json(patients);
    if (path === "/api/v1/samples/") return json(samples);
    if (path === "/api/v1/pipeline/jobs") return json(jobs);
    if (path === "/api/v1/reports/") return json(reports);
    if (path.startsWith("/api/v1/reports/")) {
      const report = reports.find(r=>path.endsWith(r.id));
      return report ? json(report) : fail("Report not found",404);
    }
    if (path === "/api/v1/variants/" || path === "/api/v1/audit/logs") return json([]);
    const days = Number(u.searchParams.get("days") || 30), term = (u.searchParams.get("search") || "").trim().toLowerCase();
    if (![7,30,90].includes(days) || term.length > 100) return fail("Invalid filter",422);
    const end = new Date(); end.setUTCHours(24,0,0,0);
    const start = new Date(end.getTime()-days*86400000);
    const within = r => new Date(r.created_at)>=start && new Date(r.created_at)<end;
    const j=jobs.filter(within), s=samples.filter(within), r=reports.filter(within);
    const counts={total_patients:patients.filter(within).length,total_samples:s.length,
      active_pipelines:j.filter(x=>["pending","running"].includes(x.status)).length,
      completed_reports:r.filter(x=>x.status==="completed").length,variants_detected:0,drug_recommendations:0};
    if (path === "/api/v1/dashboard/stats") return json(counts);
    const series=Array.from({length:days},(_,i)=>{
      const date=new Date(start.getTime()+i*86400000).toISOString().slice(0,10);
      const count=a=>a.filter(x=>x.created_at.slice(0,10)===date).length;
      return {date,samples:count(s),reports:count(r),jobs:count(j)};
    });
    const activity=[...j.map(x=>({id:x.id,kind:"pipeline",title:"Pipeline "+x.sample_label,status:x.status,date:x.created_at})),
      ...r.map(x=>({id:x.id,kind:"report",title:"Report "+x.report_type,status:x.status,date:x.created_at}))]
      .filter(x=>(x.title+" "+x.status).toLowerCase().includes(term)).sort((a,b)=>b.date.localeCompare(a.date));
    const statuses={}; for(const x of j) statuses[x.status]=(statuses[x.status]||0)+1;
    return json({days,timezone:"UTC",start:start.toISOString(),end:end.toISOString(),counts,series,
      pipeline_status:Object.entries(statuses).map(([status,count])=>({status,count})),activity});
  } catch (error) { return path === "/api/v1/health" ? json({status:"unavailable",stage,error_type:error?.name || "Error"},503) : fail("Demo database unavailable",503); }
}
