-- Run as the project owner. The raw saves and auth records remain untouched.
-- At cutover, populate initial_accounts once in the private project with one
-- row per existing save. Keep account IDs and the approved roster out of Git.
-- Only IDs absent from that snapshot use automatic registration.
begin;
create schema if not exists moryang_admin;
revoke all on schema moryang_admin from public, anon, authenticated;
create table if not exists moryang_admin.initial_accounts (
  user_id uuid primary key,
  included boolean not null
);
alter table moryang_admin.initial_accounts enable row level security;
revoke all on table moryang_admin.initial_accounts from public, anon, authenticated;

-- Never silently publish an unclassified existing database on a fresh install.
do $$
begin
  if exists(select from public.moryang_dev_saves)
     and not exists(select from moryang_admin.initial_accounts)
     and to_regclass('moryang_admin.player_stats') is null then
    raise exception 'Classify existing account IDs in moryang_admin.initial_accounts before installing the views';
  end if;
end $$;

-- Keep the level cap and old experience conversion in sync with keeperFrom().
create or replace view moryang_admin.player_stats with (security_invoker=true) as
with players as (
  select s.user_id, s.innkeeper, s.inn_level, s.play_seconds, s.device, s.updated_at,
    case when jsonb_typeof(s.save_data->'gold')='number' then trunc((s.save_data->>'gold')::numeric) end as gold,
    case when jsonb_typeof(s.save_data->'discovered')='array' then jsonb_array_length(s.save_data->'discovered') end as guests,
    case when s.save_data#>>'{keeper,lv}' ~ '^[0-9]{1,3}$'
      then greatest(1,least(99,(s.save_data#>>'{keeper,lv}')::int)) else 1 end as player_level,
    case when s.save_data#>>'{keeper,exp}' ~ '^[0-9]{1,16}$'
      then (s.save_data#>>'{keeper,exp}')::numeric else 0 end as raw_exp,
    case when s.save_data#>'{keeper,expScale}'='2'::jsonb then 1 else 7.5 end as exp_factor
  from public.moryang_dev_saves s
  left join moryang_admin.initial_accounts i using(user_id)
  where s.save_data->>'archiveEdition'='public'
    and nullif(btrim(s.innkeeper),'') is not null
    and i.included is distinct from false
)
select user_id, innkeeper, inn_level, gold, guests, play_seconds, device, updated_at, player_level,
  case when player_level=99 then 0 else least(75+75*player_level-1,floor(raw_exp*exp_factor))::int end as player_exp
from players;

create or replace view moryang_admin.player_ranking with (security_invoker=true) as
select rank() over (order by player_level desc, player_exp desc) as position,
  user_id, innkeeper, player_level, player_exp
from moryang_admin.player_stats;

revoke all on moryang_admin.player_stats, moryang_admin.player_ranking from public, anon, authenticated;
commit;
