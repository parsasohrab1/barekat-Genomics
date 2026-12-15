"use strict";
const $=id=>document.getElementById(id);
let token=null, user=null, orgs=[], role=null;
const message=t=>{$("message").textContent=t;};
async function api(path,body) {
  const headers={}; if(token) headers.Authorization="Bearer "+token;
  if(body!==undefined) headers["Content-Type"]="application/json";
  const res=await fetch("/api/workspace/"+path,{method:body===undefined?"GET":"POST",headers,
    body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
  if(!res.ok) {
    if(res.status===401 && !path.startsWith("auth/")) clearSession();
    throw Error(res.status===401?"ورود لازم است یا نشست پایان یافته است":res.status===403?"دسترسی مجاز نیست":"درخواست انجام نشد ("+res.status+")");
  }
  return res.json();
}
function clearSession(){token=null;user=null;orgs=[];role=null;$("auth").hidden=false;$("session").hidden=true;$("password").value="";}
function el(tag,text){const n=document.createElement(tag);n.textContent=text;return n;}
function button(text,action){const b=el("button",text);b.type="button";b.onclick=()=>run(action);return b;}
async function run(fn){try{message("");await fn();}catch(e){message(e.message||"خطای ارتباط");}}
function onForm(id,fn){$(id).addEventListener("submit",e=>{e.preventDefault();run(fn);});}
function org(){return $("org").value;}
async function refreshOrgs(preferred){
  orgs=await api("orgs"); const select=$("org");select.replaceChildren();
  for(const o of orgs){const opt=el("option",o.name);opt.value=o.id;select.append(opt);}
  if(preferred && orgs.some(o=>o.id===preferred))select.value=preferred;
  await refresh();
}
async function refresh(){
  const id=org(); role=null;$("documents").replaceChildren();$("events").replaceChildren();
  $("member-form").hidden=true;$("document-form").hidden=true;$("audit-section").hidden=true;
  if(!id)return;
  const [members,docs]=await Promise.all([api("members?org="+id),api("documents?org="+id)]);
  role=members.find(m=>m.user_id===user)?.role;
  $("member-form").hidden=role!=="owner";
  $("document-form").hidden=!["owner","editor"].includes(role);
  $("audit-section").hidden=!["owner","reviewer"].includes(role);
  if(role==="owner"){
    const list=el("div","");list.append(el("h3","اعضای سازمان"));
    for(const m of members){
      const row=el("p",m.user_id+" · "+m.role+" ");
      if(m.role!=="owner")row.append(button("حذف عضویت",async()=>{
        if(!confirm("دسترسی این عضو به سازمان حذف شود؟"))return;
        await api("member/remove",{p_org:id,p_user:m.user_id});await refresh();
      }));
      list.append(row);
    }
    $("documents").append(list);
  }
  for(const d of docs){
    const row=el("div","");row.className="item";
    row.append(el("strong",d.title+" · "+d.status),el("p",d.source_name+" · "+d.source_version),
      el("p","SHA-256: "+d.source_sha256),el("p","دریافت: "+d.retrieved_at));
    const transition=async action=>{await api("document/transition",{p_org:id,p_document:d.id,p_action:action});await refresh();};
    if(d.status==="draft" && ["owner","editor"].includes(role) && (d.author_id===user||role==="owner"))
      row.append(button("ارسال برای بازبینی",()=>transition("submit")));
    if(d.status==="in_review" && ["owner","reviewer"].includes(role) && d.author_id!==user){
      row.append(button("تأیید",()=>transition("approve")),button("رد",()=>transition("reject")));
    }
    row.append(button("دریافت FHIR Task",()=>download("mygen-task.json",toTask(d))));
    $("documents").append(row);
  }
  if(!docs.length)$("documents").append(el("p","مستندی ثبت نشده است."));
  if(!$("audit-section").hidden){
    const events=await api("events?org="+id);
    for(const ev of events)$("events").append(el("p",ev.created_at+" · "+ev.action+" · "+ev.object_id));
  }
}
function download(name,data){
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function toTask(d){
  const fields={source:d.source_name,version:d.source_version,url:d.source_url,sha256:d.source_sha256,retrieved:d.retrieved_at};
  return {resourceType:"Task",id:d.id,status:({draft:"draft",in_review:"in-progress",approved:"completed",rejected:"rejected"})[d.status],
    intent:"proposal",description:d.title,input:Object.entries(fields).map(([k,v])=>({type:{text:"MYGEN "+k},valueString:v}))};
}
async function authenticate(signup){
  const result=await api(signup?"auth/signup":"auth/login",{email:$("email").value,password:$("password").value});
  $("password").value="";
  if(!result.access_token){message("برای ادامه ایمیل تأیید حساب را بررسی کنید.");return;}
  token=result.access_token;user=result.user_id;
  $("auth").hidden=true;$("session").hidden=false;$("identity").textContent=user;
  await refreshOrgs();
}
onForm("auth-form",()=>authenticate(false));
$("signup").onclick=()=>run(async()=>{if($("auth-form").reportValidity())await authenticate(true);});
$("logout").onclick=()=>run(async()=>{try{await api("auth/logout",{});}finally{clearSession();}message("خارج شدید.");});
$("org").onchange=()=>run(refresh);
onForm("org-form",async()=>{const id=await api("org/create",{p_name:$("org-name").value});$("org-form").reset();await refreshOrgs(id);});
onForm("member-form",async()=>{await api("member/add",{p_org:org(),p_user:$("member-id").value,p_role:$("member-role").value});$("member-form").reset();await refresh();message("عضو افزوده شد.");});
onForm("document-form",async()=>{
  await api("document/create",{p_org:org(),p_title:$("title").value,p_source:$("source").value,
    p_version:$("version").value,p_url:$("url").value,p_sha256:$("sha").value,p_retrieved:new Date($("retrieved").value).toISOString()});
  $("document-form").reset();await refresh();message("پیش‌نویس ثبت شد.");
});
$("import").onchange=()=>run(async()=>{
  const file=$("import").files[0];if(!file)return;if(file.size>16384)throw Error("فایل بزرگ است");
  const task=JSON.parse(await file.text());if(task.resourceType!=="Task"||task.intent!=="proposal"||task.status!=="draft")throw Error("فقط Task پیش‌نویس پذیرفته می‌شود");
  const fields={};for(const item of task.input||[])if(item?.type?.text?.startsWith("MYGEN ") && typeof item.valueString==="string")fields[item.type.text.slice(6)]=item.valueString;
  if(!task.description||!["source","version","url","sha256","retrieved"].every(k=>fields[k]))throw Error("فراداده ناقص است");
  $("title").value=task.description;$("source").value=fields.source;$("version").value=fields.version;$("url").value=fields.url;$("sha").value=fields.sha256;
  const date=new Date(fields.retrieved);if(Number.isNaN(date.getTime()))throw Error("تاریخ نامعتبر");
  $("retrieved").value=new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);
  $("import").value="";message("فرم آماده است. پس از بررسی آن را ثبت کنید.");
});
onForm("feedback-form",async()=>download("mygen-usability.json",{score:$("score").value,topic:$("topic").value}));
