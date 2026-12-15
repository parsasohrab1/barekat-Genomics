const ASSETS=__ASSETS__;
const jobs=["completed","running","pending","completed","failed"].map((status,i)=>({id:"00000000-0000-4000-8000-00000000010"+i,sample_id:"00000000-0000-4000-8000-00000000020"+i,sample_label:"DEMO-"+(i+1),module:"pharmacogenomics",stage:status==="completed"?"complete":status,status,qc_metrics:null,error_message:null,started_at:null,completed_at:null,created_at:"2026-12-0"+(i+1)+"T10:00:00Z"}));
const reports=[0,1].map(i=>({id:"00000000-0000-4000-8000-00000000030"+i,patient_id:"00000000-0000-4000-8000-00000000040"+i,report_type:"demo",status:"completed",summary:"Synthetic demonstration record",drug_recommendations:null,clinical_content:null,variant_summary:null,created_at:"2026-12-0"+(i+1)+"T11:00:00Z",finalized_at:null}));
const patients=Array.from({length:5},(_,i)=>({id:"00000000-0000-4000-8000-00000000040"+i,external_id:"DEMO-"+(i+1),age:null,gender:null,ehr_patient_id:null,created_at:"2026-12-01T10:00:00Z"}));
const samples=patients.map((p,i)=>({id:"00000000-0000-4000-8000-00000000020"+i,patient_id:p.id,patient_external_id:p.external_id,sample_id:"DEMO-"+(i+1),file_type:"VCF",status:"uploaded",genome_build:"GRCh38",created_at:p.created_at}));
const user={id:"00000000-0000-4000-8000-000000000001",email:"admin@barekat.local",full_name:"Read-only Demo",role:"admin",is_active:true};
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
async function unpack(a){const b=Uint8Array.from(atob(a.data),c=>c.charCodeAt(0));return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();}
export default {async fetch(req){
 const u=new URL(req.url),p=u.pathname;
 if(p==="/api/v1/auth/login" && req.method==="POST"){
  const f=new URLSearchParams(await req.text());
  if(f.get("username")!=="admin@barekat.local" || f.get("password")!=="admin123")return json({detail:"Use the public demo credentials"},401);
  return json({access_token:"public-demo",token_type:"bearer",user});
 }
 if(p.startsWith("/api/v1/")){
  if(p==="/api/v1/health")return json({status:"ok",mode:"demo"});
  if(req.headers.get("Authorization")!=="Bearer public-demo")return json({detail:"Demo sign-in required"},401);
  if(req.method!=="GET")return json({detail:"Read-only demo. Clinical operations are disabled."},403);
  if(p==="/api/v1/auth/me")return json(user);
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
 const a=ASSETS[p] || (!p.startsWith("/assets/")?ASSETS["/index.html"]:null);
 if(!a)return new Response("Not found",{status:404});
 let body=await unpack(a);
 if(a.type==="text/html"){
  let html=new TextDecoder().decode(body);
  html=html.replace("<body>",'<body><div style="position:fixed;bottom:8px;right:8px;z-index:99999;background:#17324d;color:white;padding:7px 12px;border-radius:8px;font:12px sans-serif">Cloudflare · Read-only demo · No clinical data</div>');
  body=html;
 }
 return new Response(req.method==="HEAD"?null:body,{headers:{"Content-Type":a.type,"X-Content-Type-Options":"nosniff","Cache-Control":a.type==="text/html"?"no-store":"public, max-age=3600"}});
}};