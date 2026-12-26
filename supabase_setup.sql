-- Cloudbase Poster: run this ONCE in Supabase -> SQL Editor -> New query -> paste -> Run.
-- BEFORE running, change the two lines marked  <<< EDIT  near the bottom.

-- ===== Tables =====
create table if not exists public.items (
  id bigint generated always as identity primary key,
  kind text not null,
  status text not null,
  hook text,
  caption text,
  alt_captions jsonb default '[]'::jsonb,
  urls jsonb default '[]'::jsonb,
  thumb_url text,
  sources jsonb default '[]'::jsonb,
  scheduled_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  published_at timestamptz,
  container_id text,
  ig_media_id text,
  permalink text,
  attempts int default 0,
  error text,
  results jsonb default '{}'::jsonb,
  released boolean default false
);
create table if not exists public.used_files (
  path text primary key, item_id bigint, used_at timestamptz, reason text
);
create table if not exists public.settings (key text primary key, value text);
create table if not exists public.commands (
  id bigint generated always as identity primary key,
  command text not null,
  done boolean default false,
  created_at timestamptz default now()
);
create table if not exists public.private_config (key text primary key, value text);

-- ===== Security: only you (a logged-in user) can use the web page =====
alter table public.items enable row level security;
alter table public.used_files enable row level security;
alter table public.settings enable row level security;
alter table public.commands enable row level security;
alter table public.private_config enable row level security;

revoke all on public.items, public.used_files, public.settings, public.commands, public.private_config from anon, authenticated;

grant select on public.items, public.settings to authenticated;
grant update (status, caption, scheduled_at, error) on public.items to authenticated;
grant insert (command) on public.commands to authenticated;

drop policy if exists items_read on public.items;
create policy items_read on public.items for select to authenticated using (true);
drop policy if exists items_update on public.items;
create policy items_update on public.items for update to authenticated
  using (status in ('PENDING','APPROVED')) with check (status in ('PENDING','APPROVED','SKIPPED'));
drop policy if exists settings_read on public.settings;
create policy settings_read on public.settings for select to authenticated using (true);
drop policy if exists commands_insert on public.commands;
create policy commands_insert on public.commands for insert to authenticated with check (command = 'prep');

-- ===== Instant start: Supabase tells GitHub to run the job when you tap Post now / Prepare now =====
create extension if not exists pg_net;

insert into public.private_config (key, value) values
  ('github_repo',  'YOUR_GITHUB_USERNAME/cloudbase-poster'),   -- <<< EDIT: your-username/your-repo-name
  ('github_token', 'PASTE_YOUR_GITHUB_TOKEN_HERE')             -- <<< EDIT: the fine-grained token (Actions: read & write)
on conflict (key) do update set value = excluded.value;

create or replace function public.dispatch_run() returns void
language plpgsql security definer set search_path = public, extensions as $$
declare repo text; tok text;
begin
  select value into repo from public.private_config where key = 'github_repo';
  select value into tok  from public.private_config where key = 'github_token';
  if repo is null or tok is null then return; end if;
  perform net.http_post(
    url := 'https://api.github.com/repos/' || repo || '/actions/workflows/run.yml/dispatches',
    headers := jsonb_build_object('Authorization', 'Bearer ' || tok, 'Accept', 'application/vnd.github+json',
      'X-GitHub-Api-Version', '2022-11-28', 'User-Agent', 'cloudbase-supabase', 'Content-Type', 'application/json'),
    body := jsonb_build_object('ref', 'main'));
end $$;
revoke execute on function public.dispatch_run() from public, anon;
grant execute on function public.dispatch_run() to authenticated, service_role;

create or replace function public.trg_items() returns trigger language plpgsql as $$
begin
  if new.status = 'APPROVED' and old.status is distinct from 'APPROVED'
     and new.scheduled_at <= now() + interval '2 minutes' then
    perform public.dispatch_run();
  end if;
  return new;
end $$;
drop trigger if exists items_dispatch on public.items;
create trigger items_dispatch after update on public.items for each row execute function public.trg_items();

create or replace function public.trg_commands() returns trigger language plpgsql as $$
begin perform public.dispatch_run(); return new; end $$;
drop trigger if exists commands_dispatch on public.commands;
create trigger commands_dispatch after insert on public.commands for each row execute function public.trg_commands();
