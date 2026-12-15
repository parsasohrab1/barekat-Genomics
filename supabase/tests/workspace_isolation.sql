-- STAGING ONLY. Run on a disposable Supabase project after workspace.sql.
-- Creates synthetic auth rows in a transaction and rolls back. Do not run
-- where auth.users has external side-effect triggers.
begin;
create temporary table mygen_test_users (n integer primary key, id uuid not null);
insert into mygen_test_users values (1,gen_random_uuid()),(2,gen_random_uuid());
insert into auth.users(id,email,aud,role)
select id,'mygen-test-'||id::text||'@example.invalid','authenticated','authenticated' from mygen_test_users;
grant select on mygen_test_users to authenticated;
set local role authenticated;
do $$
declare a uuid; b uuid; org_a uuid; org_b uuid; doc uuid; n integer;
begin
 select id into a from mygen_test_users where mygen_test_users.n=1;
 select id into b from mygen_test_users where mygen_test_users.n=2;
 perform set_config('request.jwt.claim.sub',a::text,true);
 org_a := public.mygen_create_org('Test organization A');
 doc := public.mygen_create_document(org_a,'Test document','Test source','v1',
   'https://example.org/reference',repeat('a',64),now());
 perform public.mygen_transition(org_a,doc,'submit');
 begin
   perform public.mygen_transition(org_a,doc,'approve');
   raise exception 'Self approval unexpectedly succeeded';
 exception when insufficient_privilege then null;
 end;
 perform set_config('request.jwt.claim.sub',b::text,true);
 org_b := public.mygen_create_org('Test organization B');
 select count(*) into n from public.mygen_documents where id=doc;
 if n<>0 then raise exception 'Cross-organization read allowed'; end if;
 begin
   perform public.mygen_transition(org_a,doc,'approve');
   raise exception 'Cross-organization transition allowed';
 exception when insufficient_privilege then null;
 end;
 begin
   update public.mygen_documents set status='approved' where id=doc;
   raise exception 'Direct write allowed';
 exception when insufficient_privilege then null;
 end;
 perform set_config('request.jwt.claim.sub',a::text,true);
 perform public.mygen_add_member(org_a,b,'reviewer');
 perform set_config('request.jwt.claim.sub',b::text,true);
 perform public.mygen_transition(org_a,doc,'approve');
 select count(*) into n from public.mygen_documents where id=doc and status='approved';
 if n<>1 then raise exception 'Reviewer approval failed'; end if;
 perform set_config('request.jwt.claim.sub',a::text,true);
 perform public.mygen_remove_member(org_a,b);
 perform set_config('request.jwt.claim.sub',b::text,true);
 select count(*) into n from public.mygen_documents where id=doc;
 if n<>0 then raise exception 'Revoked member can read'; end if;
end $$;
reset role;
rollback;
