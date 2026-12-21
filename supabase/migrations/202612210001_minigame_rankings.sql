-- 공개판에서 사용하는 익명 계정과 기존 순위표의 등록 기준을 그대로 사용한다.
-- 저장 원문, 계정 ID, 직전 성적은 공개하지 않는다. 동률은 표시 단위(0.01초)로 판정한다.
begin;
create or replace function public.moryang_minigame_rankings(game_id text)
returns table (
  "position" bigint, innkeeper text, best_cs integer,
  is_me boolean, tied boolean, outfit jsonb
)
language sql stable security definer
set search_path = ''
as $$
  with roster as materialized (
    select p.user_id, p.innkeeper,
      s.save_data #> array['challengeRecords', game_id, 'bestCs'] as score
    from moryang_admin.player_stats p join public.moryang_dev_saves s using (user_id)
    where game_id in ('sweep','dance','cards','shisen')
  ), valid as (
    select user_id, innkeeper,
      case when jsonb_typeof(score) = 'number' and score::text ~ '^[1-9][0-9]{0,5}$'
        then score::text::integer end as cs
    from roster
  ), ranked as (
    select user_id, innkeeper, cs,
      rank() over (order by cs) as place,
      count(*) over (partition by cs) > 1 as tied,
      row_number() over (order by cs, innkeeper, user_id) as seat
    from valid where cs is not null
  ), viewer as (select auth.uid() as id)
  select r.place, r.innkeeper, r.cs, r.user_id = v.id, r.tied,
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
  where exists (select from roster p where p.user_id = v.id)
  order by r.seat;
$$;

revoke all on function public.moryang_minigame_rankings(text) from public, anon, authenticated;
grant execute on function public.moryang_minigame_rankings(text) to authenticated;
comment on function public.moryang_minigame_rankings(text) is
  '등록한 주인장이 영웅 챌린지의 게임별 최고 기록 및 공동 순위를 조회한다.';
commit;
