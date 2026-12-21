-- 공개판 저장 소유권은 기기별 auth.uid()에 그대로 둔다. 집계만 저장별로 한다.
begin;

-- 키가 없던 시절의 기기 이동은 운영자가 확인한 두 기기만 연결한다.
-- 이전 브라우저가 새 게임을 시작하거나 다른 백업을 가져오면 그 기록은 따로 센다.
create table moryang_admin.legacy_transfers (
  user_id uuid primary key,
  transfer_id uuid not null,
  innkeeper text not null,
  opened text not null,
  hp_prefix text not null,
  player_key text check (player_key ~ '^[0-9a-f]{32}$')
);
alter table moryang_admin.legacy_transfers enable row level security;
revoke all on moryang_admin.legacy_transfers from public, anon, authenticated;
create index legacy_transfer_keys on moryang_admin.legacy_transfers (player_key);

create function moryang_admin.backup_key(data jsonb)
returns text language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(data->'playerId') = 'string'
    and data->>'playerId' ~ '^[0-9a-f]{32}$' then data->>'playerId' end
$$;
revoke all on function moryang_admin.backup_key(jsonb) from public, anon, authenticated;

-- 이전 두 기기가 각자 발급한 첫 키도 같은 묶음으로 남겨 다음 기기 이동까지 유지한다.
create function moryang_admin.remember_transfer_key()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  update moryang_admin.legacy_transfers l
    set player_key = moryang_admin.backup_key(new.save_data)
    where l.user_id = new.user_id and l.player_key is null
      and new.save_data->>'archiveEdition' = 'public'
      and l.innkeeper = new.innkeeper and l.opened = new.save_data#>>'{keeper,since}'
      and l.hp_prefix = left(new.save_data#>>'{keeper,hpUps}',16);
  return null;
end $$;
revoke all on function moryang_admin.remember_transfer_key() from public, anon, authenticated;
create trigger remember_transfer_key after update on public.moryang_dev_saves
  for each row when (new.save_data->>'playerId' is distinct from old.save_data->>'playerId')
  execute function moryang_admin.remember_transfer_key();

-- 기존 공개판·운영자 명단 필터와 경험치 환산을 기기별로 먼저 적용한다.
create view moryang_admin.player_devices with (security_invoker=true) as
with devices as (
  select s.user_id, s.innkeeper, s.inn_level, s.play_seconds, s.device, s.updated_at,
    moryang_admin.backup_key(s.save_data) as player_key,
    s.save_data#>>'{keeper,since}' as opened, left(s.save_data#>>'{keeper,hpUps}',16) as hp_prefix,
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
select d.*,
  case when player_level=99 then 0 else least(75+75*player_level-1,floor(raw_exp*exp_factor))::int end as player_exp,
  coalesce('transfer:'||a.transfer_id, 'transfer:'||l.transfer_id,
           'save:'||d.player_key, 'device:'||d.user_id) as player_group
from devices d
left join moryang_admin.legacy_transfers l on d.player_key is null
  and d.user_id=l.user_id and d.innkeeper=l.innkeeper and d.opened=l.opened and d.hp_prefix=l.hp_prefix
left join (
  select player_key, min(transfer_id::text) as transfer_id from moryang_admin.legacy_transfers
  where player_key is not null group by player_key having count(distinct transfer_id)=1
) a on d.player_key=a.player_key;
revoke all on moryang_admin.player_devices from public, anon, authenticated;

-- 순위와 의상은 가장 앞선 한 저장에서 뽑는다. 기기 시계는 백업에 포함되지 않는다.
-- 대표 계정이 바뀌어도 기기별 접속 시간은 합치고 마지막 접속 기기와 시각은 함께 표시한다.
create or replace view moryang_admin.player_stats with (security_invoker=true) as
with choices as (
  select d.*,
    row_number() over (partition by player_group order by player_level desc, inn_level desc nulls last,
      player_exp desc, updated_at desc, user_id) as choice,
    sum(play_seconds) over (partition by player_group) as seconds_total,
    first_value(device) over (partition by player_group order by updated_at desc, user_id) as last_device,
    max(updated_at) over (partition by player_group) as last_update
  from moryang_admin.player_devices d
)
select user_id, innkeeper, inn_level, gold, guests,
  least(seconds_total,9223372036854775807)::bigint as play_seconds,
  last_device as device, last_update as updated_at, player_level, player_exp
from choices where choice=1;

create or replace view moryang_admin.player_ranking with (security_invoker=true) as
select rank() over (order by player_level desc, inn_level desc nulls last, player_exp desc) as position,
  user_id, innkeeper, player_level, player_exp, inn_level
from moryang_admin.player_stats;
revoke all on moryang_admin.player_stats, moryang_admin.player_ranking from public, anon, authenticated;

-- 새로 받은 키가 없는 옛 백업에만 사용한다. 호출 전 실제 기기 이전 사실을 따로 확인해야 한다.
-- 후보가 더 있거나 개업일·처음 16회 체력 증가 이력이 다르면 바꾸지 않는다.
create function moryang_admin.link_legacy_transfer(owner_name text)
returns void language plpgsql set search_path = '' as $$
declare
  pair_id uuid := gen_random_uuid();
  linked int;
begin
  perform 1 from public.moryang_dev_saves where innkeeper=owner_name for update;
  with candidates as materialized (
    select * from moryang_admin.player_devices where innkeeper=owner_name
  ), verified as (
    select 1 from candidates
    having count(*)=2 and count(distinct player_group)=2
      and count(*) filter (where device='computer')=1 and count(*) filter (where device='iPad')=1
      and count(opened)=2 and min(opened)=max(opened) and min(opened) ~ '^[1-9][0-9]{0,7}$'
      and count(hp_prefix)=2 and min(hp_prefix)=max(hp_prefix)
      and min(hp_prefix) ~ '^[12]{16}$' and min(hp_prefix)<>'2121212121212121'
      and min(player_level)>=17
      and bool_and(player_group not like 'transfer:%')
  )
  insert into moryang_admin.legacy_transfers(user_id,transfer_id,innkeeper,opened,hp_prefix,player_key)
    select user_id,pair_id,innkeeper,opened,hp_prefix,player_key from candidates cross join verified;
  get diagnostics linked = row_count;
  if linked<>2 then raise exception 'No unique matching PC/iPad transfer. No records linked.'; end if;
end $$;
revoke all on function moryang_admin.link_legacy_transfer(text) from public, anon, authenticated;

create or replace function public.moryang_rankings()
returns table (
  "position" bigint, innkeeper text, player_level integer, inn_level integer,
  is_me boolean, tied boolean, outfit jsonb
)
language sql stable security definer
set search_path = ''
as $$
  with membership as materialized (
    select user_id, player_group from moryang_admin.player_devices
  ), viewer as (
    select player_group from membership where user_id = (select auth.uid())
  ), roster as materialized (
    select r."position", r.user_id, r.innkeeper, r.player_level, r.inn_level, m.player_group,
      row_number() over (order by r."position", r.innkeeper, r.user_id) as seat,
      count(*) over (partition by r."position") > 1 as tied
    from moryang_admin.player_ranking r join membership m using (user_id)
  )
  select r."position", r.innkeeper, r.player_level, r.inn_level,
    r.player_group = v.player_group, r.tied,
    case when r.seat <= 3 then (
      select coalesce(jsonb_object_agg(item.key, item.value), '{}'::jsonb)
      from jsonb_each_text(case when jsonb_typeof(s.save_data #> '{costume,equipped}') = 'object'
        then s.save_data #> '{costume,equipped}' else '{}'::jsonb end) as item
      where item.key in ('hat','face','top','outer','bottom','shoes','gloves','back',
                         'background','prop','floor','hand','hair','accessory','effect')
        and item.value ~ '^costume-[0-9]{3}$'
        and (s.save_data #> '{costume,owned}') ? item.value
    ) else '{}'::jsonb end
  from roster r cross join viewer v
  left join public.moryang_dev_saves s on r.seat <= 3 and s.user_id = r.user_id
  order by r.seat;
$$;

revoke all on function public.moryang_rankings() from public, anon, authenticated;
grant execute on function public.moryang_rankings() to authenticated;
comment on function public.moryang_rankings() is
  '등록된 주인장 전용 순위표. 공동 순위는 그대로 두고 단상에 설 세 명의 착용 ID만 추가한다.';
commit;
