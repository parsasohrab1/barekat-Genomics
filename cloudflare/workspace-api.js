// Authenticated governance metadata only. Supabase validates JWTs and enforces RLS.
async function workspaceApi(req, env) {
  const reply=(data,status=200)=>json(data,status);
  let origin;
  try { origin=new URL(env.MYGEN_SUPABASE_URL); } catch { return reply({detail:"Configuration unavailable"},503); }
  if(origin.protocol!=="https:" || !/^[a-z0-9]+\.supabase\.co$/.test(origin.hostname) ||
    origin.username || origin.password || origin.port || origin.pathname!=="/" || origin.search ||
    origin.hash || !env.MYGEN_SUPABASE_KEY) return reply({detail:"Configuration unavailable"},503);
  const u=new URL(req.url), path=u.pathname.slice("/api/workspace/".length);
  const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  const auth=req.headers.get("authorization");
  let endpoint, method=req.method, body;
  const authRoutes={"auth/login":"/auth/v1/token?grant_type=password","auth/signup":"/auth/v1/signup",
    "auth/logout":"/auth/v1/logout?scope=local"};
  const rpcFields={
    "org/create":["p_name"],"member/add":["p_org","p_user","p_role"],"member/remove":["p_org","p_user"],
    "document/create":["p_org","p_title","p_source","p_version","p_url","p_sha256","p_retrieved"],
    "document/transition":["p_org","p_document","p_action"]
  };
  if(Object.hasOwn(authRoutes,path) && method==="POST") {
    endpoint=authRoutes[path];
    if(path==="auth/logout" && !/^Bearer [A-Za-z0-9._-]+$/.test(auth||"")) return reply({detail:"Sign in required"},401);
  } else {
    if(!/^Bearer [A-Za-z0-9._-]+$/.test(auth||"")) return reply({detail:"Sign in required"},401);
    if(method==="GET" && ["orgs","members","documents","events"].includes(path)) {
      const org=u.searchParams.get("org");
      if(path!=="orgs" && !uuid.test(org||"")) return reply({detail:"Organization required"},400);
      const tables={orgs:"mygen_orgs",members:"mygen_members",documents:"mygen_documents",events:"mygen_events"};
      const fields={orgs:"id,name,created_at",members:"org_id,user_id,role",
        documents:"id,org_id,author_id,title,source_name,source_version,source_url,source_sha256,retrieved_at,status,reviewer_id,created_at,updated_at",
        events:"id,org_id,actor_id,action,object_id,created_at"};
      const q=new URLSearchParams({select:fields[path],limit:"500"});
      if(path!=="orgs") q.set("org_id","eq."+org);
      if(path==="events") q.set("order","created_at.desc");
      if(path==="documents") q.set("order","created_at.desc");
      endpoint="/rest/v1/"+tables[path]+"?"+q;
    } else if(method==="POST" && Object.hasOwn(rpcFields,path)) {
      const names={"org/create":"mygen_create_org","member/add":"mygen_add_member","member/remove":"mygen_remove_member",
        "document/create":"mygen_create_document","document/transition":"mygen_transition"};
      endpoint="/rest/v1/rpc/"+names[path];
    } else return reply({detail:"Not found"},404);
  }
  if(method==="POST" && path!=="auth/logout") {
    if(!req.headers.get("content-type")?.toLowerCase().startsWith("application/json")) return reply({detail:"JSON required"},415);
    try {
      const reader=req.body?.getReader(); if(!reader) throw Error();
      const chunks=[]; let size=0;
      for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;
        if(size>8192){await reader.cancel();return reply({detail:"Request too large"},413);}chunks.push(value);}
      const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length;}
      const input=JSON.parse(new TextDecoder().decode(bytes));
      if(!input || typeof input!=="object" || Array.isArray(input)) throw Error();
      const allowed=path.startsWith("auth/")?["email","password"]:rpcFields[path];
      if(Object.keys(input).some(k=>!allowed.includes(k)) || allowed.some(k=>typeof input[k]!=="string")) throw Error();
      body=JSON.stringify(input);
    } catch {return reply({detail:"Invalid request"},400);}
  }
  const headers=new Headers({apikey:env.MYGEN_SUPABASE_KEY,Accept:"application/json"});
  if(auth && !["auth/login","auth/signup"].includes(path)) headers.set("Authorization",auth);
  if(body) headers.set("Content-Type","application/json");
  try {
    const res=await fetch(new URL(endpoint,origin).toString(),{method,headers,body,redirect:"manual",signal:AbortSignal.timeout(15000)});
    if(res.status>=300 && res.status<400) return reply({detail:"Unexpected redirect"},502);
    if(!res.ok) return reply({detail:res.status===401?"Sign in required":res.status===403?"Access denied":"Request rejected"},res.status);
    if(path==="auth/login" || path==="auth/signup") {
      const data=await res.json();
      return reply({access_token:data.access_token||null,expires_at:data.expires_at||null,
        user_id:data.user?.id||data.id||null,confirmation_required:!data.access_token});
    }
    if(res.status===204) return reply(null);
    const raw=await res.text();
    return new Response(raw||"null",{status:200,headers:{"Content-Type":"application/json","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
  } catch {return reply({detail:"Service unavailable"},503);}
}
