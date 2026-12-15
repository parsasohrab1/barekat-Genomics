import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const read=name=>readFile(new URL(name,import.meta.url),"utf8");
const source=(await read("./dashboard-demo.template.js")).replace("__ASSETS__","{}")
  .replace("__SUPABASE_BACKEND__",await read("./supabase-backend.js"))
  .replace("__WORKSPACE_API__",await read("./workspace-api.js"));
const {default:worker}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
const env={MYGEN_SUPABASE_URL:"https://abc123.supabase.co",MYGEN_SUPABASE_KEY:"publishable-test"};
const req=(path,options={})=>new Request("https://example.test/api/workspace/"+path,options);
const token={authorization:"Bearer user.jwt.token"};
const org="00000000-0000-4000-8000-000000000001";
test("rejects missing credentials, unknown paths and unscoped queries",async()=>{
  assert.equal((await worker.fetch(req("orgs"),env)).status,401);
  assert.equal((await worker.fetch(req("documents",{headers:token}),env)).status,400);
  assert.equal((await worker.fetch(req("anything",{headers:token}),env)).status,404);
  assert.equal((await worker.fetch(req("orgs",{headers:token}),{...env,MYGEN_SUPABASE_URL:"https://evil.test"})).status,503);
});
test("forwards the user JWT to RLS and fixes the table and filters",async()=>{
  const original=globalThis.fetch;
  globalThis.fetch=async (url,options)=>{
    const u=new URL(url);
    assert.equal(u.pathname,"/rest/v1/mygen_documents");
    assert.equal(u.searchParams.get("org_id"),"eq."+org);
    assert.equal(u.searchParams.has("evil"),false);
    assert.equal(options.headers.get("Authorization"),"Bearer user.jwt.token");
    assert.equal(options.redirect,"manual");
    return Response.json([]);
  };
  try{assert.equal((await worker.fetch(req("documents?org="+org+"&evil=1",{headers:token}),env)).status,200);}
  finally{globalThis.fetch=original;}
});
test("rejects unknown RPC fields and oversized requests",async()=>{
  const headers={...token,"content-type":"application/json"};
  assert.equal((await worker.fetch(req("org/create",{method:"POST",headers,body:JSON.stringify({p_name:"test",extra:"x"})}),env)).status,400);
  assert.equal((await worker.fetch(req("org/create",{method:"POST",headers,body:JSON.stringify({p_name:"x".repeat(9000)})}),env)).status,413);
});
test("login response never exposes refresh tokens",async()=>{
  const original=globalThis.fetch;
  globalThis.fetch=async()=>Response.json({access_token:"jwt",refresh_token:"secret",user:{id:org}});
  try{
    const r=await worker.fetch(req("auth/login",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({email:"test@example.test",password:"example-password"})}),env);
    assert.equal((await r.json()).refresh_token,undefined);
    assert.equal(r.headers.get("cache-control"),"no-store");
  }finally{globalThis.fetch=original;}
});
