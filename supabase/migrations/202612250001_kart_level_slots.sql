-- 다음 공개판에 들어갈 것을 순위표가 받게 한다. 지금 공개판의 순위와 기록은 바뀌지 않는다.
--   1. 영웅 챌린지의 카트 경주(kart) 기록. best_cs는 달린 시간(1/100초)이고 작을수록 위다.
--   2. 여관 주인 최고 레벨 99 → 200
--   3. 1~3위 모습에 원피스(onepiece)와 머리 장식(ornament)
begin;

alter table moryang_admin.challenge_bests drop constraint challenge_bests_game_id_check;
alter table moryang_admin.challenge_bests add constraint challenge_bests_game_id_check
  check (game_id in ('sweep','dance','cards','shisen','archery','kart'));

create or replace function moryang_admin.save_challenge_bests(player uuid)
returns void language sql set search_path = '' as $$
  insert into moryang_admin.challenge_bests as previous (player_group, game_id, best_cs)
  select p.player_group, g.id, score.cs::text::integer
  from moryang_admin.player_devices p
  join public.moryang_dev_saves s using (user_id)
  cross join (values ('sweep'),('dance'),('cards'),('shisen'),('archery'),('kart')) g(id)
  cross join lateral (select s.save_data #> array['challengeRecords',g.id,'bestCs'] as cs) score
  where p.user_id = player and jsonb_typeof(score.cs) = 'number'
    and score.cs::text ~ '^[1-9][0-9]{0,5}$'
  on conflict (player_group, game_id) do update set best_cs = excluded.best_cs
  where excluded.best_cs < previous.best_cs;
$$;
revoke all on function moryang_admin.save_challenge_bests(uuid) from public, anon, authenticated;

create or replace view moryang_admin.player_devices with (security_invoker=true) as
with devices as (
  select s.user_id, s.innkeeper, s.inn_level, s.play_seconds, s.device, s.updated_at,
    moryang_admin.backup_key(s.save_data) as player_key,
    s.save_data#>>'{keeper,since}' as opened, left(s.save_data#>>'{keeper,hpUps}',16) as hp_prefix,
    case when jsonb_typeof(s.save_data->'gold')='number' then trunc((s.save_data->>'gold')::numeric) end as gold,
    case when jsonb_typeof(s.save_data->'discovered')='array' then jsonb_array_length(s.save_data->'discovered') end as guests,
    case when s.save_data#>>'{keeper,lv}' ~ '^[0-9]{1,3}$'
      then greatest(1,least(200,(s.save_data#>>'{keeper,lv}')::int)) else 1 end as player_level,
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
  case when player_level=200 then 0 else least(75+75*player_level-1,floor(raw_exp*exp_factor))::int end as player_exp,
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
                         'background','prop','floor','hand','hair','accessory','effect',
                         'onepiece','ornament')
        and item.value ~ '^costume-[0-9]{3}$'
        and (s.save_data #> '{costume,owned}') ? item.value
    ) else '{}'::jsonb end
  from roster r cross join viewer v
  left join public.moryang_dev_saves s on r.seat <= 3 and s.user_id = r.user_id
  order by r.seat;
$$;
revoke all on function public.moryang_rankings() from public, anon, authenticated;
grant execute on function public.moryang_rankings() to authenticated;
commit;
