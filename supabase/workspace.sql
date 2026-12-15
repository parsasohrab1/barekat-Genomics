-- Apply once to a dedicated Supabase project. Creates new objects only.
-- This workspace stores governance metadata only. Never enter patient data.
begin;
create table public.mygen_orgs (
 id uuid primary key default gen_random_uuid(),
 name text not null check (char_length(name) between 2 and 100),
 created_at timestamptz not null default now()
);
create table public.mygen_members (
 org_id uuid not null references public.mygen_orgs(id),
 user_id uuid not null references auth.users(id),
 role text not null check (role in ('owner','editor','reviewer','viewer')),
 primary key (org_id,user_id)
);
create table public.mygen_documents (
 id uuid primary key default gen_random_uuid(),
 org_id uuid not null references public.mygen_orgs(id),
 author_id uuid not null references auth.users(id),
 title text not null check (char_length(title) between 1 and 160),
 source_name text not null check (char_length(source_name) between 1 and 120),
 source_version text not null check (char_length(source_version) between 1 and 80),
 source_url text not null check (source_url ~ '^https://[^/@?#[:space:]]+(/[^?#[:space:]]*)?$' and char_length(source_url)<=500),
 source_sha256 text not null check (source_sha256 ~ '^[0-9a-f]{64}$'),
 retrieved_at timestamptz not null,
 status text not null default 'draft' check (status in ('draft','in_review','approved','rejected')),
 reviewer_id uuid references auth.users(id),
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table public.mygen_events (
 id uuid primary key default gen_random_uuid(),
 org_id uuid not null references public.mygen_orgs(id),
 actor_id uuid not null references auth.users(id),
 action text not null,
 object_id uuid not null,
 created_at timestamptz not null default now()
);
create index on public.mygen_documents(org_id);
create index on public.mygen_events(org_id,created_at desc);
alter table public.mygen_orgs enable row level security;
alter table public.mygen_members enable row level security;
alter table public.mygen_documents enable row level security;
alter table public.mygen_events enable row level security;
revoke all on public.mygen_orgs,public.mygen_members,public.mygen_documents,public.mygen_events from public,anon,authenticated;
grant select on public.mygen_orgs,public.mygen_members,public.mygen_documents,public.mygen_events to authenticated;

create function public.mygen_role(p_org uuid) returns text
language sql stable security definer set search_path = '' as $$
 select m.role from public.mygen_members m where m.org_id=p_org and m.user_id=auth.uid()
$$;
revoke all on function public.mygen_role(uuid) from public,anon;
grant execute on function public.mygen_role(uuid) to authenticated;
create policy mygen_org_read on public.mygen_orgs for select to authenticated using (public.mygen_role(id) is not null);
create policy mygen_member_read on public.mygen_members for select to authenticated using (public.mygen_role(org_id) is not null);
create policy mygen_document_read on public.mygen_documents for select to authenticated using (public.mygen_role(org_id) is not null);
create policy mygen_event_read on public.mygen_events for select to authenticated using (public.mygen_role(org_id) in ('owner','reviewer'));

create function public.mygen_create_org(p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); o uuid;
begin
 if u is null then raise insufficient_privilege; end if;
 insert into public.mygen_orgs(name) values (btrim(p_name)) returning id into o;
 insert into public.mygen_members values(o,u,'owner');
 insert into public.mygen_events(org_id,actor_id,action,object_id) values(o,u,'org.created',o);
 return o;
end $$;
create function public.mygen_add_member(p_org uuid,p_user uuid,p_role text) returns void
language plpgsql security definer set search_path = '' as $$
begin
 if public.mygen_role(p_org) is distinct from 'owner' then raise insufficient_privilege; end if;
 if p_role is null or p_role not in ('editor','reviewer','viewer') then raise invalid_parameter_value; end if;
 insert into public.mygen_members(org_id,user_id,role) values(p_org,p_user,p_role);
 insert into public.mygen_events(org_id,actor_id,action,object_id) values(p_org,auth.uid(),'member.added',p_user);
end $$;
create function public.mygen_remove_member(p_org uuid,p_user uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
 if public.mygen_role(p_org) is distinct from 'owner' then raise insufficient_privilege; end if;
 delete from public.mygen_members where org_id=p_org and user_id=p_user and role<>'owner';
 if not found then raise no_data_found; end if;
 insert into public.mygen_events(org_id,actor_id,action,object_id) values(p_org,auth.uid(),'member.removed',p_user);
end $$;
create function public.mygen_create_document(p_org uuid,p_title text,p_source text,p_version text,
 p_url text,p_sha256 text,p_retrieved timestamptz) returns uuid
language plpgsql security definer set search_path = '' as $$
declare d uuid;
begin
 if coalesce(public.mygen_role(p_org),'') not in ('owner','editor') then raise insufficient_privilege; end if;
 insert into public.mygen_documents(org_id,author_id,title,source_name,source_version,source_url,source_sha256,retrieved_at)
 values(p_org,auth.uid(),btrim(p_title),btrim(p_source),btrim(p_version),p_url,lower(p_sha256),p_retrieved) returning id into d;
 insert into public.mygen_events(org_id,actor_id,action,object_id) values(p_org,auth.uid(),'document.created',d);
 return d;
end $$;
create function public.mygen_transition(p_org uuid,p_document uuid,p_action text) returns void
language plpgsql security definer set search_path = '' as $$
declare d public.mygen_documents%rowtype; r text := public.mygen_role(p_org); next_status text;
begin
 if r is null then raise insufficient_privilege; end if;
 select * into d from public.mygen_documents where id=p_document and org_id=p_org for update;
 if not found then raise no_data_found; end if;
 if p_action='submit' and d.status='draft' and (d.author_id=auth.uid() or r='owner') and r in ('owner','editor') then
   next_status := 'in_review';
 elsif p_action in ('approve','reject') and d.status='in_review' and r in ('owner','reviewer') and d.author_id<>auth.uid() then
   next_status := case when p_action='approve' then 'approved' else 'rejected' end;
 else raise insufficient_privilege; end if;
 update public.mygen_documents set status=next_status, reviewer_id=case when p_action in ('approve','reject') then auth.uid() else null end,
 updated_at=now() where id=d.id;
 insert into public.mygen_events(org_id,actor_id,action,object_id) values(p_org,auth.uid(),'document.'||next_status,d.id);
end $$;
revoke all on function public.mygen_create_org(text),public.mygen_add_member(uuid,uuid,text),public.mygen_remove_member(uuid,uuid),
 public.mygen_create_document(uuid,text,text,text,text,text,timestamptz),public.mygen_transition(uuid,uuid,text) from public,anon;
grant execute on function public.mygen_create_org(text),public.mygen_add_member(uuid,uuid,text),public.mygen_remove_member(uuid,uuid),
 public.mygen_create_document(uuid,text,text,text,text,text,timestamptz),public.mygen_transition(uuid,uuid,text) to authenticated;
commit;
