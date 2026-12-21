-- 공개판에서 사용하는 익명 계정과 기존 순위표의 등록 기준을 그대로 사용한다.
-- 저장 원문, 계정 ID, 직전 성적은 공개하지 않는다. 동률은 표시 단위(0.01초)로 판정한다.
begin;

-- 여관 레벨 순위와 분리한다. 예전 백업을 복원해도 등록된 최고 기록은 느려지지 않는다.
create table if not exists moryang_admin.challenge_bests (
  player_group text not null,
  game_id text not null check (game_id in ('sweep','dance','cards','shisen')),
  best_cs integer not null check (best_cs between 1 and 999999),
  primary key (player_group, game_id)
);
alter table moryang_admin.challenge_bests enable row level security;
revoke all on moryang_admin.challenge_bests from public, anon, authenticated;

-- 기존 등록 기준을 통과한 공개판 계정만 처리한다. 게임 이름과 시간은 허용된 값만 받는다.
create or replace function moryang_admin.save_challenge_bests(player uuid)
returns void language sql set search_path = '' as $$
  insert into moryang_admin.challenge_bests as previous (player_group, game_id, best_cs)
  select p.player_group, g.id, score.cs::text::integer
  from moryang_admin.player_devices p
  join public.moryang_dev_saves s using (user_id)
  cross join (values ('sweep'),('dance'),('cards'),('shisen')) g(id)
  cross join lateral (select s.save_data #> array['challengeRecords',g.id,'bestCs'] as cs) score
  where p.user_id = player and jsonb_typeof(score.cs) = 'number'
    and score.cs::text ~ '^[1-9][0-9]{0,5}$'
  on conflict (player_group, game_id) do update set best_cs = excluded.best_cs
  where excluded.best_cs < previous.best_cs;
$$;
revoke all on function moryang_admin.save_challenge_bests(uuid) from public, anon, authenticated;

-- 기존 저장의 순서 검사와 권한 검사를 통과한 뒤에만 반영한다.
create or replace function moryang_admin.on_challenge_save()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if tg_op = 'UPDATE' and new.save_data->'challengeRecords' is not distinct from old.save_data->'challengeRecords'
     and new.save_data->>'playerId' is not distinct from old.save_data->>'playerId'
     and new.innkeeper is not distinct from old.innkeeper
     and new.save_data->>'archiveEdition' is not distinct from old.save_data->>'archiveEdition'
  then return null; end if;
  perform moryang_admin.save_challenge_bests(new.user_id);
  return null;
end;
$$;
revoke all on function moryang_admin.on_challenge_save() from public, anon, authenticated;
create or replace trigger moryang_challenge_save
  after insert or update of save_data on public.moryang_dev_saves
  for each row when (new.save_data->>'archiveEdition' = 'public' and new.save_data ? 'challengeRecords')
  execute function moryang_admin.on_challenge_save();

-- 이미 등록된 개인 기록도 같은 규칙으로 옮긴다.
select moryang_admin.save_challenge_bests(user_id)
  from public.moryang_dev_saves where save_data ? 'challengeRecords';

create or replace function public.moryang_minigame_rankings(game_id text)
returns table (
  "position" bigint, innkeeper text, best_cs integer,
  is_me boolean, tied boolean, outfit jsonb
)
language sql stable security definer
set search_path = ''
as $$
  with membership as materialized (
    select user_id, player_group from moryang_admin.player_devices
  ), valid as (
    select p.user_id, p.innkeeper, m.player_group, b.best_cs as cs
    from moryang_admin.player_stats p join membership m using (user_id)
    join moryang_admin.challenge_bests b using (player_group)
    where b.game_id = $1
  ), ranked as (
    select user_id, innkeeper, player_group, cs,
      rank() over (order by cs) as place,
      count(*) over (partition by cs) > 1 as tied,
      row_number() over (order by cs, innkeeper, user_id) as seat
    from valid
  ), viewer as (select player_group from membership where user_id = (select auth.uid()))
  select r.place, r.innkeeper, r.cs, r.player_group = v.player_group, r.tied,
    case when r.seat <= 3 then (
      select coalesce(jsonb_object_agg(item.key, item.value), '{}'::jsonb)
      from jsonb_each_text(case when jsonb_typeof(s.save_data #> '{costume,equipped}') = 'object'
        then s.save_data #> '{costume,equipped}' else '{}'::jsonb end) as item
      where item.key in ('hat','face','top','outer','bottom','shoes','gloves','back',
                         'background','prop','floor','hand','hair','accessory','effect')
        and item.value ~ '^costume-[0-9]{3}$'
        and (s.save_data #> '{costume,owned}') ? item.value
    ) else '{}'::jsonb end
  from ranked r cross join viewer v
  left join public.moryang_dev_saves s on r.seat <= 3 and s.user_id = r.user_id
  order by r.seat;
$$;

revoke all on function public.moryang_minigame_rankings(text) from public, anon, authenticated;
grant execute on function public.moryang_minigame_rankings(text) to authenticated;
comment on function public.moryang_minigame_rankings(text) is
  '등록한 주인장이 영웅 챌린지의 게임별 최고 기록 및 공동 순위를 조회한다.';
commit;
