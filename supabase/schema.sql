-- Run in YOUR free-tier project. No public policies: only server-side service role.
create table if not exists public.observations (
 id uuid primary key,
 timestamp timestamptz not null,
 text text not null,
 objects jsonb not null,
 sharpness double precision not null,
 image_path text not null
);
alter table public.observations enable row level security;
insert into storage.buckets (id, name, public)
values ('observations', 'observations', false) on conflict do nothing;
-- Archive retention must delete storage objects AND rows. A row DELETE alone
-- does not remove the file. Do not enable archive without arranging that job.
