import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
const read = name => readFile(new URL(name,import.meta.url),"utf8");
const source=(await read("./dashboard-demo.template.js")).replace("__ASSETS__","{}")
  .replace("__SUPABASE_BACKEND__",await read("./supabase-backend.js")).replace("__WORKSPACE_API__",await read("./workspace-api.js"));
const {default:worker}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
const env={MYGEN_SUPABASE_URL:"https://abc123.supabase.co",MYGEN_SUPABASE_KEY:"publishable-test"};
test("rejects unsafe configuration and unauthenticated requests",async()=>{
  assert.equal((await worker.fetch(new Request("https://x/api/v1/health"),{...env,MYGEN_SUPABASE_URL:"https://evil.example"})).status,503);
  assert.equal((await worker.fetch(new Request("https://x/api/v1/patients/"),env)).status,401);
  assert.equal((await worker.fetch(new Request("https://x/api/v1/patients/",{method:"POST",headers:{authorization:"Bearer public-demo"}}),env)).status,403);
});
test("reads only the demo table and computes analytics",async()=>{
  const original=globalThis.fetch;
  globalThis.fetch=async (url,options)=>{
    assert.equal(new URL(url).pathname,"/rest/v1/mygen_demo_records");
    assert.equal(options.headers.apikey,"publishable-test");
    return Response.json([{id:"1",kind:"sample",label:"DEMO-1",status:"uploaded",created_at:new Date().toISOString()}]);
  };
  try {
    const response=await worker.fetch(new Request("https://x/api/v1/dashboard/analytics?days=7",{headers:{authorization:"Bearer public-demo"}}),env);
    const data=await response.json();
    assert.equal(data.counts.total_samples,1);
    assert.equal(data.series.length,7);
    assert.equal(response.headers.get("cache-control"),"no-store");
  } finally {globalThis.fetch=original;}
});
test("fails closed on database error",async()=>{
  const original=globalThis.fetch; globalThis.fetch=async()=>new Response(null,{status:500});
  try {assert.equal((await worker.fetch(new Request("https://x/api/v1/health"),env)).status,503);}
  finally {globalThis.fetch=original;}
});
