import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFile,writeFile,mkdir} from "node:fs/promises";
import {fileURLToPath,pathToFileURL} from "node:url";
import {dirname,resolve} from "node:path";

const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const args=process.argv.slice(2);
const value=flag=>{const i=args.indexOf(flag);return i<0?null:args[i+1];};
const live=value("--live"), output=value("--output");
if(args.some(x=>x.startsWith("--") && !["--live","--output","--revision"].includes(x)) ||
   ["--live","--output","--revision"].some(x=>args.includes(x)&&(!value(x)||value(x).startsWith("--"))))
  throw Error("Usage: node qualification/qualify.mjs [--live https://...workers.dev] [--output file] [--revision SHA]");
let origin;
if(live){
  origin=new URL(live);
  if(origin.protocol!=="https:" || !origin.hostname.endsWith(".workers.dev") ||
     origin.username || origin.password || origin.port || origin.pathname!=="/" || origin.search || origin.hash)
    throw Error("Live target must be an HTTPS workers.dev origin");
}
const workerPath=resolve(root,"cloudflare/worker.js");
const code=await readFile(workerPath);
const sha256=createHash("sha256").update(code).digest("hex");
const {default:worker}=await import(pathToFileURL(workerPath).href);
const checks=[];
async function check(scope,name,fn){
  const start=performance.now();
  try{await fn();checks.push({scope,name,result:"PASS",duration_ms:Math.round(performance.now()-start)});}
  catch(e){checks.push({scope,name,result:"FAIL",duration_ms:Math.round(performance.now()-start),
    error_type:e?.name||"Error"});}
}
const date=new Date().toISOString();
const fixture=[];
for(const [kind,count,base] of [["patient",3,400],["sample",3,200],["pipeline",3,100],["report",2,300]]){
  for(let i=1;i<=count;i++)fixture.push({id:`00000000-0000-4000-8000-${String(base+i).padStart(12,"0")}`,
    kind,parent_id:null,label:"DEMO-"+i,status:kind==="pipeline"&&i===3?"pending":"completed",created_at:date});
}
const env={MYGEN_SUPABASE_URL:"https://fixture.supabase.co",MYGEN_SUPABASE_KEY:"fixture-publishable"};
const local=(path,options={})=>worker.fetch(new Request("https://local.test"+path,options),env);
const bearer={authorization:"Bearer public-demo"};
const originalFetch=globalThis.fetch;
let upstreamRequests=0,upstreamMode="ok";
globalThis.fetch=async (url,options)=>{
  upstreamRequests++;
  const u=new URL(url);
  assert.equal(u.origin,"https://fixture.supabase.co");
  assert.equal(u.pathname,"/rest/v1/mygen_demo_records");
  assert.equal(options.headers.apikey,"fixture-publishable");
  assert.equal(options.redirect,"manual");
  if(upstreamMode==="failure")return new Response(null,{status:503});
  return Response.json(fixture);
};
try{
  await check("fixture","database health",async()=>{
    const r=await local("/api/v1/health");assert.equal(r.status,200);
    assert.deepEqual(await r.json(),{status:"healthy",mode:"supabase-demo",read_only:true,clinical_processing:false});
  });
  await check("fixture","authentication and read-only boundary",async()=>{
    const before=upstreamRequests;
    assert.equal((await local("/api/v1/patients/")).status,401);
    assert.equal((await local("/api/v1/patients/",{method:"POST",headers:bearer})).status,403);
    assert.equal((await local("/workspace")).status,404);
    assert.equal((await local("/api/workspace/orgs",{headers:bearer})).status,404);
    assert.equal(upstreamRequests,before);
  });
  await check("fixture","public demo login",async()=>{
    const body=new URLSearchParams({username:"admin@mygen.local",password:"admin123"});
    const r=await local("/api/v1/auth/login",{method:"POST",body});
    assert.equal(r.status,200);assert.equal((await r.json()).access_token,"public-demo");
    const bad=await local("/api/v1/auth/login",{method:"POST",body:new URLSearchParams({username:"wrong",password:"wrong"})});
    assert.equal(bad.status,401);
  });
  for(const days of [7,30,90])await check("fixture",`analytics ${days} days`,async()=>{
    const r=await local(`/api/v1/dashboard/analytics?days=${days}`,{headers:bearer});
    assert.equal(r.status,200);assert.equal(r.headers.get("cache-control"),"no-store");
    const d=await r.json();assert.equal(d.series.length,days);assert.equal(d.counts.total_samples,3);
    assert.equal(d.counts.completed_reports,2);
    assert.equal(d.series.reduce((n,x)=>n+x.samples,0),d.counts.total_samples);
  });
  await check("fixture","invalid filter and search",async()=>{
    assert.equal((await local("/api/v1/dashboard/analytics?days=999",{headers:bearer})).status,422);
    const r=await local("/api/v1/dashboard/analytics?days=7&search=unmatched",{headers:bearer});
    assert.equal((await r.json()).activity.length,0);
  });
  await check("fixture","database failure is closed",async()=>{
    upstreamMode="failure";try{assert.equal((await local("/api/v1/health")).status,503);}
    finally{upstreamMode="ok";}
  });
}finally{globalThis.fetch=originalFetch;}
if(origin){
  const request=async(path,options={})=>fetch(new URL(path,origin),{
    ...options,redirect:"error",signal:AbortSignal.timeout(15000)});
  await check("live","database health",async()=>{
    const r=await request("/api/v1/health");assert.equal(r.status,200);
    const d=await r.json();assert.equal(d.mode,"supabase-demo");assert.equal(d.status,"healthy");
    assert.equal(d.clinical_processing,false);
  });
  await check("live","unauthenticated and write denial",async()=>{
    assert.equal((await request("/api/v1/patients/")).status,401);
    assert.equal((await request("/api/v1/patients/",{method:"POST",headers:bearer})).status,403);
    assert.equal((await request("/workspace")).status,404);
  });
  await check("live","public demo login",async()=>{
    const r=await request("/api/v1/auth/login",{method:"POST",body:new URLSearchParams({username:"admin@mygen.local",password:"admin123"})});
    assert.equal(r.status,200);assert.equal((await r.json()).access_token,"public-demo");
  });
  for(const days of [7,30,90])await check("live",`analytics ${days} days`,async()=>{
    const r=await request(`/api/v1/dashboard/analytics?days=${days}`,{headers:bearer});
    assert.equal(r.status,200);assert.equal(r.headers.get("cache-control"),"no-store");
    const d=await r.json();assert.equal(d.series.length,days);
    assert.ok(Number.isInteger(d.counts.total_samples) && d.counts.total_samples>0);
    assert.equal(d.series.reduce((n,x)=>n+x.samples,0),d.counts.total_samples);
  });
}
const report={schema_version:1,scope:"MYGEN read-only synthetic metadata dashboard",
  observed_at_utc:date,revision:value("--revision"),worker_sha256:sha256,node:process.version,
  live_target:origin?.origin||null,checks,assessment:{
    software_fixture:checks.some(c=>c.scope==="fixture"&&c.result==="FAIL")?"FAIL":"PASS",
    live:!origin?"NOT_RUN":checks.some(c=>c.scope==="live"&&c.result==="FAIL")?"FAIL":"PASS",
    independent_security_review:"NOT_RUN",clinical_validation:"NOT_RUN",
    representative_lab_acceptance:"NOT_RUN",trl5_confirmed:false}};
const json=JSON.stringify(report,null,2)+"\n";
if(output){const file=resolve(output);await mkdir(dirname(file),{recursive:true});await writeFile(file,json);}
process.stdout.write(json);
if(checks.some(c=>c.result==="FAIL"))process.exitCode=1;
