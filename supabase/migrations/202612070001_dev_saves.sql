-- 모량여관 개발판: 한 브라우저의 익명 계정당 최신 기록 한 건을 보관한다.
begin;

create table public.moryang_dev_saves (
  user_id uuid primary key references auth.users(id) on delete cascade,
  revision bigint not null check (revision > 0),
  device text not null,
  play_seconds bigint not null check (play_seconds >= 0),
  save_data jsonb not null check (jsonb_typeof(save_data) = 'object'),
  innkeeper text generated always as (save_data ->> 'innkeeper') stored,
  inn_level integer generated always as ((save_data ->> 'inn')::integer) stored,
  updated_at timestamptz not null default now()
);

alter table public.moryang_dev_saves enable row level security;
revoke all on public.moryang_dev_saves from public, anon, authenticated;
grant select on public.moryang_dev_saves to authenticated;
grant insert (user_id, revision, device, play_seconds, save_data),
      update (user_id, revision, device, play_seconds, save_data)
  on public.moryang_dev_saves to authenticated;

create policy read_own_save on public.moryang_dev_saves for select to authenticated
  using (user_id = (select auth.uid()));
create policy insert_own_save on public.moryang_dev_saves for insert to authenticated
  with check (user_id = (select auth.uid()));
create policy update_own_save on public.moryang_dev_saves for update to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

-- 오래 걸린 요청이 새 탭에서 이미 보낸 최신 기록을 덮어쓰지 않게 한다.
create function public.moryang_dev_save_before_update()
returns trigger language plpgsql set search_path = '' as $$
begin
  if new.revision <= old.revision then return null; end if;
  new.updated_at := now();
  new.play_seconds := greatest(old.play_seconds, new.play_seconds);
  return new;
end;
$$;

create trigger moryang_dev_save_order
  before update on public.moryang_dev_saves
  for each row execute function public.moryang_dev_save_before_update();

commit;
