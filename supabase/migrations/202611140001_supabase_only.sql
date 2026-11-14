-- Supabase is the ONLY persistent application platform. Apply with supabase db push.
do $$ begin
  if exists(select 1 from storage.objects where bucket_id='observations') then
    raise exception 'Nonempty observations bucket: review existing cloud data before migration';
  end if;
end $$;
create extension if not exists pgcrypto;

create table public.profiles (
  id uuid primary key references auth.users(id) on delete restrict,
  display_name text not null default '' check (length(display_name)<=100),
  language text not null default 'en' check (language in ('en','fr')),
  created_at timestamptz not null default now()
);
create function public.create_profile() returns trigger language plpgsql security definer
set search_path=public,pg_temp as $$
begin insert into public.profiles(id) values(new.id) on conflict do nothing; return new; end $$;
create trigger auth_user_profile after insert on auth.users for each row execute function public.create_profile();
insert into public.profiles(id) select id from auth.users on conflict do nothing;

create table public.devices (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references public.profiles(id),
  name text not null check(length(name) between 1 and 80),
  platform text not null check(platform in ('quest','android','web')),
  created_at timestamptz not null default now(), unique(user_id,name,platform), unique(id,user_id)
);
create table public.camera_sessions (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references public.profiles(id),
  device_id uuid not null, started_at timestamptz not null default now(), ended_at timestamptz,
  foreign key(device_id,user_id) references public.devices(id,user_id), unique(id,user_id)
);
create table public.observations (
  id uuid primary key, user_id uuid not null references public.profiles(id), session_id uuid not null,
  timestamp timestamptz not null, created_at timestamptz not null default now(),
  expires_at timestamptz not null default now()+interval '24 hours',
  status text not null default 'pending' check(status in ('pending','ready','deleting')),
  image_path text not null unique, content_hash text not null check(content_hash ~ '^[a-f0-9]{64}$'),
  byte_size integer not null check(byte_size between 1 and 150000),
  text text not null default '' check(length(text)<=12000),
  info text not null default '' check(length(info)<=2000),
  object_text text not null default '', processing jsonb not null default '{}',
  sharpness double precision not null check(sharpness>=0 and sharpness<'Infinity'::float8),
  search_document tsvector generated always as
    (to_tsvector('simple',coalesce(text,'')||' '||coalesce(info,'')||' '||coalesce(object_text,''))) stored,
  foreign key(session_id,user_id) references public.camera_sessions(id,user_id),
  unique(user_id,content_hash), unique(id,user_id),
  check(image_path=user_id::text||'/'||id::text||'.jpg')
);
create index observations_search on public.observations using gin(search_document);
create index observations_owner_time on public.observations(user_id,timestamp desc);
create table public.detected_objects (
  id uuid primary key default gen_random_uuid(), observation_id uuid not null,
  user_id uuid not null references public.profiles(id),
  label text not null check(length(label) between 1 and 80),
  confidence double precision not null check(confidence>=0 and confidence<=1),
  box jsonb not null check(jsonb_typeof(box)='array' and jsonb_array_length(box)=4),
  distance_m double precision check(distance_m>=0.15 and distance_m<=8),
  distance_status text not null default 'unavailable' check(distance_status in ('unavailable','approximate_current_depth')),
  check((distance_m is null and distance_status='unavailable') or (distance_m is not null and distance_status='approximate_current_depth')),
  foreign key(observation_id,user_id) references public.observations(id,user_id) on delete cascade
);
create table public.questions (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references public.profiles(id),
  timestamp timestamptz not null default now(), expires_at timestamptz not null default now()+interval '24 hours',
  question text not null check(length(question) between 1 and 500),
  answer text not null check(length(answer) between 1 and 4000),
  language text not null check(language in ('en','fr')), provider text not null,
  unique(id,user_id)
);
create table public.answer_evidence (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references public.profiles(id),
  question_id uuid not null, observation_id uuid references public.observations(id) on delete set null,
  original_observation_id uuid not null,
  foreign key(question_id,user_id) references public.questions(id,user_id) on delete cascade
);
-- Persistent retry/lease state lives in PostgreSQL, never in a local queue/database.
create table public.storage_cleanup_jobs (
  id uuid primary key default gen_random_uuid(),
  observation_id uuid unique references public.observations(id), user_id uuid,
  image_path text not null unique, not_before timestamptz not null default now()+interval '2 minutes',
  lease_until timestamptz, lease_token uuid, attempts integer not null default 0,
  last_error text check(length(last_error)<=80)
);

alter table public.profiles enable row level security;
alter table public.devices enable row level security;
alter table public.camera_sessions enable row level security;
alter table public.observations enable row level security;
alter table public.detected_objects enable row level security;
alter table public.questions enable row level security;
alter table public.answer_evidence enable row level security;
alter table public.storage_cleanup_jobs enable row level security;
create policy own_profiles on public.profiles for select to authenticated using(id=(select auth.uid()));
create policy edit_profile on public.profiles for update to authenticated using(id=(select auth.uid())) with check(id=(select auth.uid()));
create policy own_devices on public.devices for select to authenticated using(user_id=(select auth.uid()));
create policy own_sessions on public.camera_sessions for select to authenticated using(user_id=(select auth.uid()));
create policy own_observations on public.observations for select to authenticated using(user_id=(select auth.uid()) and status='ready' and expires_at>now());
create policy own_objects on public.detected_objects for select to authenticated using(user_id=(select auth.uid()) and exists(select 1 from public.observations o where o.id=observation_id and o.status='ready'));
create policy own_questions on public.questions for select to authenticated using(user_id=(select auth.uid()) and expires_at>now());
create policy own_evidence on public.answer_evidence for select to authenticated using(user_id=(select auth.uid()) and exists(select 1 from public.questions q where q.id=question_id));
-- Cleanup jobs have no authenticated policies: only the bounded service-role worker uses them.
revoke all on public.profiles,public.devices,public.camera_sessions,public.observations,public.detected_objects,public.questions,public.answer_evidence,public.storage_cleanup_jobs from anon,authenticated;
grant select on public.profiles,public.devices,public.camera_sessions,public.observations,public.detected_objects,public.questions,public.answer_evidence to authenticated;
grant update(display_name,language) on public.profiles to authenticated;
grant all on public.profiles,public.devices,public.camera_sessions,public.observations,public.detected_objects,public.questions,public.answer_evidence,public.storage_cleanup_jobs to service_role;

create function public.start_camera_session(p_name text,p_platform text) returns uuid
language plpgsql security definer set search_path=public,pg_temp as $$
declare device uuid; session uuid; owner uuid:=auth.uid();
begin
  if owner is null then raise insufficient_privilege; end if;
  if (select count(*) from public.camera_sessions where user_id=owner and started_at>now()-interval '1 hour')>=30 then raise exception 'session quota' using errcode='P0001'; end if;
  insert into public.devices(user_id,name,platform) values(owner,p_name,p_platform)
    on conflict(user_id,name,platform) do update set name=excluded.name returning id into device;
  insert into public.camera_sessions(user_id,device_id) values(owner,device) returning id into session;
  return session;
end $$;

create function public.reserve_observation(p_id uuid,p_session uuid,p_hash text,p_size integer,p_timestamp timestamptz,p_sharpness double precision)
returns jsonb language plpgsql security definer set search_path=public,pg_temp as $$
declare owner uuid:=auth.uid(); existing public.observations; result public.observations;
begin
  if owner is null then raise insufficient_privilege; end if;
  -- Serialize quota and duplicate checks per user, and enforce a project-wide bounded cap.
  perform pg_advisory_xact_lock(741112);
  select * into existing from public.observations where user_id=owner and content_hash=p_hash;
  if found then return jsonb_build_object('id',existing.id,'status',existing.status,'created',false); end if;
  if not exists(select 1 from public.camera_sessions where id=p_session and user_id=owner and ended_at is null) then raise insufficient_privilege; end if;
  if p_timestamp>now()+interval '5 seconds' or p_timestamp<now()-interval '2 minutes' then raise exception 'invalid capture time'; end if;
  if (select count(*) from public.observations where user_id=owner)>=200 or (select count(*) from public.observations)>=1000 then raise exception 'memory quota' using errcode='P0001'; end if;
  insert into public.observations(id,user_id,session_id,timestamp,image_path,content_hash,byte_size,sharpness)
  values(p_id,owner,p_session,p_timestamp,owner::text||'/'||p_id::text||'.jpg',p_hash,p_size,p_sharpness) returning * into result;
  return jsonb_build_object('id',result.id,'status',result.status,'image_path',result.image_path,'created',true);
end $$;

create function public.end_camera_session(p_session uuid) returns void
language sql security definer set search_path=public,pg_temp as $$
 update public.camera_sessions set ended_at=coalesce(ended_at,now()) where id=p_session and user_id=auth.uid() $$;

create function public.finalize_observation(p_id uuid,p_text text,p_info text,p_processing jsonb,p_objects jsonb)
returns void language plpgsql security definer set search_path=public,pg_temp as $$
declare owner uuid:=auth.uid(); item jsonb;
begin
  if owner is null then raise insufficient_privilege; end if;
  perform 1 from public.observations where id=p_id and user_id=owner and status='pending' for update;
  if not found then raise exception 'pending observation not found'; end if;
  if not exists(select 1 from storage.objects s join public.observations o on o.image_path=s.name where o.id=p_id and s.bucket_id='observations') then raise exception 'image not uploaded'; end if;
  if jsonb_typeof(p_objects)<>'array' or jsonb_array_length(p_objects)>50 then raise exception 'invalid objects'; end if;
  for item in select value from jsonb_array_elements(p_objects) loop
    insert into public.detected_objects(observation_id,user_id,label,confidence,box,distance_m,distance_status)
    values(p_id,owner,item->>'label',(item->>'confidence')::float8,item->'box',
      (item->>'distance_m')::float8,coalesce(item->>'distance_status','unavailable'));
  end loop;
  update public.observations set status='ready',text=p_text,info=p_info,processing=p_processing,
    object_text=(select coalesce(string_agg(value->>'label',' '),'') from jsonb_array_elements(p_objects)) where id=p_id;
end $$;

create function public.search_observations(p_query text default '',p_since timestamptz default null,p_until timestamptz default null,p_label text default '',p_limit integer default 50)
returns jsonb language sql stable security invoker set search_path=public,pg_temp as $$
select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) from (
 select o.id,o.timestamp,o.text,o.info,o.processing,o.sharpness,o.image_path,
   coalesce((select jsonb_agg(jsonb_build_object('label',d.label,'confidence',d.confidence,'box',d.box,'distance_m',d.distance_m,'distance_status',d.distance_status)) from public.detected_objects d where d.observation_id=o.id),'[]'::jsonb) objects
 from public.observations o where o.user_id=auth.uid() and o.status='ready' and o.expires_at>now()
   and (p_since is null or o.timestamp>=p_since) and (p_until is null or o.timestamp<=p_until)
   and (p_query='' or o.search_document @@ websearch_to_tsquery('simple',left(p_query,500)))
   and (p_label='' or exists(select 1 from public.detected_objects d where d.observation_id=o.id and lower(d.label)=lower(p_label)))
 order by o.timestamp desc limit least(greatest(p_limit,1),50)
) r $$;

create function public.record_question(p_question text,p_answer text,p_language text,p_provider text,p_evidence uuid[])
returns uuid language plpgsql security definer set search_path=public,pg_temp as $$
declare owner uuid:=auth.uid(); result uuid; ref uuid;
begin
 if owner is null then raise insufficient_privilege; end if;
 if cardinality(p_evidence)>3 then raise exception 'too many references'; end if;
 if (select count(*) from public.questions where user_id=owner)>=500 then raise exception 'question quota' using errcode='P0001'; end if;
 insert into public.questions(user_id,question,answer,language,provider) values(owner,p_question,p_answer,p_language,p_provider) returning id into result;
 foreach ref in array p_evidence loop
   if not exists(select 1 from public.observations where id=ref and user_id=owner and status='ready' and expires_at>now()) then raise insufficient_privilege; end if;
   insert into public.answer_evidence(user_id,question_id,observation_id,original_observation_id) values(owner,result,ref,ref);
 end loop;
 return result;
end $$;

create function public.queue_observation_delete(p_id uuid) returns void
language plpgsql security definer set search_path=public,pg_temp as $$
declare row public.observations;
begin
 if auth.uid() is null then raise insufficient_privilege; end if;
 select * into row from public.observations where id=p_id and user_id=auth.uid() for update;
 if not found then raise exception 'not found' using errcode='P0002'; end if;
 update public.observations set status='deleting' where id=row.id;
 insert into public.storage_cleanup_jobs(observation_id,user_id,image_path) values(row.id,row.user_id,row.image_path) on conflict do nothing;
end $$;

-- Every image begins with an intent row. Storage RLS permits INSERT only while pending;
-- no client upserts/updates. A two-minute delete grace outlasts bounded in-flight uploads.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values('observations','observations',false,150000,array['image/jpeg'])
on conflict(id) do update set public=false,file_size_limit=150000,allowed_mime_types=array['image/jpeg'];
-- Use a narrowly scoped helper: ordinary SELECT RLS hides pending observations.
create function public.can_upload_observation(p_path text) returns boolean
language sql stable security definer set search_path=public,pg_temp as $$
 select exists(select 1 from public.observations where image_path=p_path and user_id=auth.uid() and status='pending' and created_at>now()-interval '5 minutes') $$;
create policy wol_selected_upload on storage.objects for insert to authenticated with check(
 bucket_id='observations' and (storage.foldername(name))[1]=(select auth.uid())::text and public.can_upload_observation(name));
create policy wol_private_read on storage.objects for select to authenticated using(
 bucket_id='observations' and (storage.foldername(name))[1]=(select auth.uid())::text and
 exists(select 1 from public.observations o where o.image_path=name and o.user_id=auth.uid() and o.status='ready' and o.expires_at>now()));

create function public.cleanup_claim(p_limit integer default 50) returns setof public.storage_cleanup_jobs
language plpgsql security definer set search_path=public,pg_temp as $$
begin
 -- service-role only. Never delete storage.objects with SQL: the Storage API must remove bytes.
 update public.observations set status='deleting' where expires_at<now() or (status='pending' and created_at<now()-interval '10 minutes');
 insert into public.storage_cleanup_jobs(observation_id,user_id,image_path)
 select id,user_id,image_path from public.observations where status='deleting' on conflict do nothing;
 -- Read Storage metadata only. API deletion below is what removes the actual stored bytes.
 -- Reconcile unreferenced objects too, including delayed uploads after a crashed request.
 insert into public.storage_cleanup_jobs(image_path)
 select s.name from storage.objects s where s.bucket_id='observations' and s.created_at<now()-interval '10 minutes'
 and not exists(select 1 from public.observations o where o.image_path=s.name) on conflict do nothing;
 delete from public.questions where expires_at<now();
 delete from public.camera_sessions s where s.started_at<now()-interval '7 days'
 and not exists(select 1 from public.observations o where o.session_id=s.id);
 return query with candidates as (
   select j.id from public.storage_cleanup_jobs j where j.not_before<=now() and (j.lease_until is null or j.lease_until<now())
   order by j.not_before limit least(greatest(p_limit,1),100) for update skip locked
 ) update public.storage_cleanup_jobs j set lease_token=gen_random_uuid(),lease_until=now()+interval '1 minute',attempts=attempts+1
 where j.id in(select c.id from candidates c) returning j.*;
end $$;
create function public.cleanup_complete(p_job uuid,p_lease uuid) returns void
language plpgsql security definer set search_path=public,pg_temp as $$
declare observation uuid;
begin
 select observation_id into observation from public.storage_cleanup_jobs where id=p_job and lease_token=p_lease for update;
 if not found then raise exception 'lease lost'; end if;
 delete from public.storage_cleanup_jobs where id=p_job;
 delete from public.observations where id=observation and status='deleting';
end $$;
create function public.cleanup_retry(p_job uuid,p_lease uuid,p_error text) returns void
language sql security definer set search_path=public,pg_temp as $$
 update public.storage_cleanup_jobs set lease_until=null,lease_token=null,last_error=left(p_error,80),
 not_before=now()+make_interval(secs=>least(3600,30*power(2,least(attempts,6)))::integer)
 where id=p_job and lease_token=p_lease $$;

-- PostgreSQL grants EXECUTE to PUBLIC by default. Revoke explicitly for every RPC.
revoke all on function public.create_profile() from public,anon,authenticated;
revoke all on function public.end_camera_session(uuid) from public,anon;
grant execute on function public.end_camera_session(uuid) to authenticated;
revoke all on function public.start_camera_session(text,text),public.reserve_observation(uuid,uuid,text,integer,timestamptz,double precision),public.finalize_observation(uuid,text,text,jsonb,jsonb),public.search_observations(text,timestamptz,timestamptz,text,integer),public.record_question(text,text,text,text,uuid[]),public.queue_observation_delete(uuid),public.can_upload_observation(text) from public,anon;
grant execute on function public.start_camera_session(text,text),public.reserve_observation(uuid,uuid,text,integer,timestamptz,double precision),public.finalize_observation(uuid,text,text,jsonb,jsonb),public.search_observations(text,timestamptz,timestamptz,text,integer),public.record_question(text,text,text,text,uuid[]),public.queue_observation_delete(uuid),public.can_upload_observation(text) to authenticated;
revoke all on function public.cleanup_claim(integer),public.cleanup_complete(uuid,uuid),public.cleanup_retry(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.cleanup_claim(integer),public.cleanup_complete(uuid,uuid),public.cleanup_retry(uuid,uuid,text) to service_role;
