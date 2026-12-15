-- Dedicated, public, synthetic-only demo dataset. Never insert patient data here.
begin;
create table public.mygen_demo_records (
  id uuid primary key,
  kind text not null check (kind in ('patient','sample','pipeline','report')),
  parent_id uuid,
  label text not null,
  status text not null,
  created_at timestamptz not null
);
alter table public.mygen_demo_records enable row level security;
revoke all on public.mygen_demo_records from public, anon, authenticated;
grant select on public.mygen_demo_records to anon;
create policy mygen_demo_read on public.mygen_demo_records for select to anon using (true);
insert into public.mygen_demo_records (id,kind,parent_id,label,status,created_at)
select ('00000000-0000-4000-8000-' || lpad((base+i)::text,12,'0'))::uuid,
       kind,
       case when parent_base is null then null else
         ('00000000-0000-4000-8000-' || lpad((parent_base+i)::text,12,'0'))::uuid end,
       'DEMO-' || i, case when kind='pipeline' and i=3 then 'pending'
                         when kind='patient' then 'active'
                         when kind='sample' then 'uploaded' else 'completed' end,
       now() - make_interval(days => i)
from generate_series(1,3) as i
cross join (values (400,'patient',null::integer),(200,'sample',400),(100,'pipeline',200),(300,'report',400))
  as kinds(base,kind,parent_base)
where kind <> 'report' or i < 3;
commit;
