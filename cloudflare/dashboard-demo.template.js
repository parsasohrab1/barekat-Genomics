const ASSETS=__ASSETS__;
const user={id:"00000000-0000-4000-8000-000000000001",email:"admin@mygen.local",full_name:"MYGEN Demo",role:"admin",is_active:true};
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
async function unpack(a){const b=Uint8Array.from(atob(a.data),c=>c.charCodeAt(0));return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();}
__SUPABASE_BACKEND__
__WORKSPACE_API__
export default {async fetch(req,env){
 const incoming=new URL(req.url);
 if(incoming.pathname.startsWith("/api/workspace/")) return workspaceApi(req,env);
 if ((env?.MYGEN_SUPABASE_URL || env?.MYGEN_SUPABASE_KEY) && incoming.pathname.startsWith("/api/v1/")) return supabaseApi(req,env);
 if(env?.MYGEN_API_ORIGIN && incoming.pathname.startsWith("/api/v1/")){
  let origin;
  try {origin=new URL(env.MYGEN_API_ORIGIN);} catch {return json({detail:"Invalid API configuration"},503);}
  if(origin.protocol!=="https:" || !origin.hostname.endsWith(".onrender.com") ||
     origin.username || origin.password || origin.port || origin.pathname!=="/" || origin.search || origin.hash)
   return json({detail:"Invalid API configuration"},503);
  const headers=new Headers();
  for(const name of ["authorization","content-type","x-organization-id","accept"])
   if(req.headers.has(name))headers.set(name,req.headers.get(name));
  try {
   const upstream=await fetch(new URL(incoming.pathname+incoming.search,origin),{
    method:req.method,headers,body:["GET","HEAD"].includes(req.method)?undefined:req.body,
    redirect:"manual",signal:AbortSignal.timeout(60000)
   });
   if(upstream.status>=300 && upstream.status<400)return json({detail:"Unexpected API redirect"},502);
   const responseHeaders=new Headers({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"});
   for(const name of ["content-type","content-disposition","www-authenticate"])
    if(upstream.headers.has(name))responseHeaders.set(name,upstream.headers.get(name));
   return new Response(upstream.body,{status:upstream.status,headers:responseHeaders});
  } catch {return json({detail:"Backend unavailable"},502);}
 }
const ago=(days)=>new Date(Date.now()-days*86400000).toISOString();
const jobs=["completed","running","pending","completed","failed"].map((status,i)=>({id:"00000000-0000-4000-8000-00000000010"+i,sample_id:"00000000-0000-4000-8000-00000000020"+i,sample_label:"DEMO-"+(i+1),module:"pharmacogenomics",stage:status==="completed"?"complete":status,status,qc_metrics:null,error_message:null,started_at:null,completed_at:null,created_at:ago(5-i)}));
const reports=[0,1].map(i=>({id:"00000000-0000-4000-8000-00000000030"+i,patient_id:"00000000-0000-4000-8000-00000000040"+i,report_type:"pharmacogenomic",status:"completed",summary:"Synthetic demonstration record",drug_recommendations:[],clinical_content:{schema_version:"1.0",executive_summary:["Synthetic demonstration record. No clinical findings."],high_priority_variants:[],drug_recommendations:[],drug_interactions:[],run_provenance:{run_id:"00000000-0000-4000-8000-00000000010"+i,pipeline_mode:"simulated",rules_version:"demo",references:[{name:"Synthetic demo fixture",version:"demo-v1",verified:false}]}},variant_summary:null,created_at:ago(3-i),finalized_at:null}));
const patients=Array.from({length:5},(_,i)=>({id:"00000000-0000-4000-8000-00000000040"+i,external_id:"DEMO-"+(i+1),age:null,gender:null,ehr_patient_id:null,created_at:ago(5)}));
const samples=patients.map((p,i)=>({id:"00000000-0000-4000-8000-00000000020"+i,patient_id:p.id,patient_external_id:p.external_id,sample_id:"DEMO-"+(i+1),file_type:"VCF",status:"uploaded",genome_build:"GRCh38",created_at:p.created_at}));
 const u=new URL(req.url),p=u.pathname;
 if(p==="/api/v1/auth/login" && req.method==="POST"){
  const f=new URLSearchParams(await req.text());
  if(f.get("username")!=="admin@mygen.local" || f.get("password")!=="admin123")return json({detail:"Use the public demo credentials"},401);
  return json({access_token:"public-demo",token_type:"bearer",user});
 }
 if(p.startsWith("/api/v1/")){
  if(p==="/api/v1/health")return json({status:"ok",mode:"demo",release:"provenance-demo-v2",read_only:true,clinical_processing:false});
  if(req.headers.get("Authorization")!=="Bearer public-demo")return json({detail:"Demo sign-in required"},401);
  if(req.method!=="GET")return json({detail:"Read-only demo. Clinical operations are disabled."},403);
  if(p==="/api/v1/auth/me")return json(user);
  if(p==="/api/v1/dashboard/analytics"){
   const days=Number(u.searchParams.get("days")||30);
   const term=(u.searchParams.get("search")||"").trim().toLowerCase();
   if(![7,30,90].includes(days)||term.length>100)return json({detail:"Invalid filter"},422);
   const end=new Date();end.setUTCHours(24,0,0,0);
   const start=new Date(end.getTime()-days*86400000);
   const within=x=>new Date(x.created_at)>=start && new Date(x.created_at)<end;
   const j=jobs.filter(within),r=reports.filter(within),s=samples.filter(within);
   const series=Array.from({length:days},(_,i)=>{
    const date=new Date(start.getTime()+i*86400000).toISOString().slice(0,10);
    const count=rows=>rows.filter(x=>x.created_at.slice(0,10)===date).length;
    return {date,samples:count(s),reports:count(r),jobs:count(j)};
   });
   const activity=[
    ...j.map(x=>({id:x.id,kind:"pipeline",title:"Pipeline "+x.sample_label,status:x.status,date:x.created_at})),
    ...r.map(x=>({id:x.id,kind:"report",title:"Report "+x.report_type,status:x.status,date:x.created_at}))
   ].filter(x=>(x.title+" "+x.status).toLowerCase().includes(term)).sort((a,b)=>b.date.localeCompare(a.date));
   const statuses={};for(const x of j)statuses[x.status]=(statuses[x.status]||0)+1;
   return json({days,timezone:"UTC",start:start.toISOString(),end:end.toISOString(),
    counts:{total_patients:patients.filter(within).length,total_samples:s.length,active_pipelines:j.filter(x=>["pending","running"].includes(x.status)).length,completed_reports:r.filter(x=>x.status==="completed").length,variants_detected:0,drug_recommendations:0},
    series,pipeline_status:Object.entries(statuses).map(([status,count])=>({status,count})),activity});
  }

  if(p==="/api/v1/dashboard/stats")return json({total_patients:5,total_samples:5,active_pipelines:2,completed_reports:2,variants_detected:0,drug_recommendations:0});
  if(p==="/api/v1/patients/")return json(patients);
  if(p==="/api/v1/samples/")return json(samples);
  if(p==="/api/v1/pipeline/jobs")return json(jobs);
  if(p==="/api/v1/reports/")return json(reports);
  if(p.startsWith("/api/v1/reports/")){const r=reports.find(x=>p==="/api/v1/reports/"+x.id);if(r)return json(r);}
  if(["/api/v1/patients/","/api/v1/samples/","/api/v1/pipeline/jobs","/api/v1/reports/","/api/v1/variants/","/api/v1/audit/logs","/api/v1/reports/review-queue","/api/v1/billing/plans"].includes(p))return json([]);
  return json({detail:"This feature is unavailable in the read-only demo"},503);
 }
 if(req.method!=="GET" && req.method!=="HEAD")return new Response("Method not allowed",{status:405});
 const a=ASSETS[p==="/workspace"?"/workspace.html":p] || (!p.startsWith("/assets/")?ASSETS["/index.html"]:null);
 if(!a)return new Response("Not found",{status:404});
 let body=await unpack(a);
 if(a.type==="text/html" && p!=="/workspace" && p!=="/workspace.html"){
  let html=new TextDecoder().decode(body);
  const label=(env?.MYGEN_SUPABASE_URL || env?.MYGEN_API_ORIGIN)?"Cloudflare · Database demo · No clinical data":"Cloudflare · Read-only demo · No clinical data";
  html=html.replace("<body>",'<body><div style="position:fixed;bottom:8px;right:8px;z-index:99999;background:#17324d;color:white;padding:7px 12px;border-radius:8px;font:12px sans-serif">'+label+'</div>');
  body=html;
 }
 return new Response(req.method==="HEAD"?null:body,{headers:{"Content-Type":a.type,"X-Content-Type-Options":"nosniff","Cache-Control":a.type==="text/html" || p==="/workspace.js" || p==="/workspace.css"?"no-store":"public, max-age=3600",...((p==="/workspace" || p==="/workspace.html")?{"Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'","Referrer-Policy":"no-referrer"}:{} )}});
}};
