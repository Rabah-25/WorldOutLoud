-- Additive optional semantic memory. Existing rows and bucket contents are preserved.
create extension if not exists vector with schema extensions;
alter table public.observations add column if not exists embedding extensions.vector(384);
alter table public.observations add column if not exists embedding_model text;

create function public.set_observation_embedding(p_id uuid,p_embedding extensions.vector(384),p_model text)
returns void language plpgsql security definer set search_path=public,extensions,pg_temp as $$
begin
 if auth.uid() is null or p_model<>'multilingual-minilm-e8f8c211-quint8-v1' then raise insufficient_privilege; end if;
 if p_embedding is null or vector_norm(p_embedding)<0.99 or vector_norm(p_embedding)>1.01 then raise exception 'invalid normalized vector'; end if;
 update public.observations set embedding=p_embedding,embedding_model=p_model
 where id=p_id and user_id=auth.uid() and status='ready' and expires_at>now();
 if not found then raise insufficient_privilege; end if;
end $$;
revoke all on function public.set_observation_embedding(uuid,extensions.vector,text) from public,anon;
grant execute on function public.set_observation_embedding(uuid,extensions.vector,text) to authenticated;

create function public.search_observations_semantic(p_embedding extensions.vector(384),p_model text,p_query text default '',p_since timestamptz default null,p_until timestamptz default null,p_label text default '',p_limit integer default 50)
returns jsonb language sql stable security invoker set search_path=public,extensions,pg_temp as $$
select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) from (
 select o.id,o.timestamp,o.text,o.info,o.processing,o.sharpness,o.image_path,
   1-(o.embedding <=> p_embedding) similarity,
   coalesce((select jsonb_agg(jsonb_build_object('label',d.label,'confidence',d.confidence,'box',d.box,'distance_m',d.distance_m,'distance_status',d.distance_status)) from public.detected_objects d where d.observation_id=o.id),'[]'::jsonb) objects
 from public.observations o where o.user_id=auth.uid() and o.status='ready' and o.expires_at>now()
 and o.embedding_model=p_model and o.embedding is not null
 and (p_since is null or o.timestamp>=p_since) and (p_until is null or o.timestamp<=p_until)
 and (p_label='' or exists(select 1 from public.detected_objects d where d.observation_id=o.id and lower(d.label)=lower(p_label)))
 and 1-(o.embedding <=> p_embedding)>=0.3
 order by ((1-(o.embedding <=> p_embedding)) + case when o.search_document @@ websearch_to_tsquery('simple',left(p_query,500)) then 0.1 else 0 end) desc,o.timestamp desc
 limit least(greatest(p_limit,1),50)
) r $$;
revoke all on function public.search_observations_semantic(extensions.vector,text,text,timestamptz,timestamptz,text,integer) from public,anon;
grant execute on function public.search_observations_semantic(extensions.vector,text,text,timestamptz,timestamptz,text,integer) to authenticated;
