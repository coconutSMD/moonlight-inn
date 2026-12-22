-- 영웅 챌린지 양궁의 최고 기록을 게임별 랭킹에 받는다. 다른 게임의 기록과 조회 함수는 그대로 둔다.
-- 양궁은 최고 점수로 겨루고 점수가 같을 때만 시간을 본다. best_cs에는 (50-점수)*10000+시간(1/100초, 최대 9999)이 들어온다.
-- 값이 작을수록 위인 것은 시간 기록과 같으므로 순위 계산과 조회 함수를 바꾸지 않는다. 47점·31.25초는 33125다.
-- 양궁이 들어간 공개판을 올리기 전에 운영자가 한 번 적용한다.
begin;

alter table moryang_admin.challenge_bests drop constraint challenge_bests_game_id_check;
alter table moryang_admin.challenge_bests add constraint challenge_bests_game_id_check
  check (game_id in ('sweep','dance','cards','shisen','archery'));

create or replace function moryang_admin.save_challenge_bests(player uuid)
returns void language sql set search_path = '' as $$
  insert into moryang_admin.challenge_bests as previous (player_group, game_id, best_cs)
  select p.player_group, g.id, score.cs::text::integer
  from moryang_admin.player_devices p
  join public.moryang_dev_saves s using (user_id)
  cross join (values ('sweep'),('dance'),('cards'),('shisen'),('archery')) g(id)
  cross join lateral (select s.save_data #> array['challengeRecords',g.id,'bestCs'] as cs) score
  where p.user_id = player and jsonb_typeof(score.cs) = 'number'
    and score.cs::text ~ '^[1-9][0-9]{0,5}$'
  on conflict (player_group, game_id) do update set best_cs = excluded.best_cs
  where excluded.best_cs < previous.best_cs;
$$;
revoke all on function moryang_admin.save_challenge_bests(uuid) from public, anon, authenticated;

comment on column moryang_admin.challenge_bests.best_cs is
  '작을수록 좋은 기록. 시간 게임은 1/100초, archery는 (50-점수)*10000+1/100초(최대 9999).';

-- 적용 전에 저장된 양궁 기록이 있으면 같은 규칙으로 옮긴다.
select moryang_admin.save_challenge_bests(user_id)
  from public.moryang_dev_saves where save_data->'challengeRecords' ? 'archery';
commit;
