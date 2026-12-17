-- 공개판 전환 시 적용. 기존 운영자 전용 명단과 같은 필터·순위를 사용한다.
begin;
create or replace function public.moryang_rankings()
returns table (
  "position" bigint, innkeeper text, player_level integer, inn_level integer,
  is_me boolean, tied boolean, outfit jsonb
)
language sql stable security definer
set search_path = ''
as $$
  with roster as materialized (
    select r."position", r.user_id, r.innkeeper, r.player_level, r.inn_level,
      row_number() over (order by r."position", r.innkeeper, r.user_id) as seat,
      count(*) over (partition by r."position") > 1 as tied
    from moryang_admin.player_ranking r
  ), viewer as (select auth.uid() as id)
  select r."position", r.innkeeper, r.player_level, r.inn_level,
    r.user_id = v.id, r.tied,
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
  where exists (select from roster p where p.user_id = v.id)
  order by r.seat;
$$;

revoke all on function public.moryang_rankings() from public, anon, authenticated;
grant execute on function public.moryang_rankings() to authenticated;
comment on function public.moryang_rankings() is
  '등록된 주인장 전용 순위표. 공동 순위는 그대로 두고 단상에 설 세 명의 착용 ID만 추가한다.';
commit;
