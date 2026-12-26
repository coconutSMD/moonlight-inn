-- psql -v ON_ERROR_STOP=1, local empty database only, after all migrations.
begin;
set local plpgsql.check_asserts=on;
do $$ begin
  if exists (select from public.moryang_dev_saves) or exists (select from moryang_admin.initial_accounts)
    then raise exception 'Only run on empty test databases'; end if;
end $$;

insert into auth.users(id) select ('00000000-0000-4000-8000-'||lpad(i::text,12,'0'))::uuid from generate_series(1,4) i;
insert into public.moryang_dev_saves(user_id,revision,device,play_seconds,updated_at,save_data)
select ('00000000-0000-4000-8000-'||lpad(i::text,12,'0'))::uuid, 1, 'iPad', 10, '2026-12-25'::timestamptz,
  jsonb_build_object('innkeeper',nick,'archiveEdition','public','inn',7,'playerId',repeat(i::text,32),
    'keeper',jsonb_build_object('lv',lv,'exp',50,'expScale',2,'since',20500,'hpUps','1'),
    'challengeRecords',jsonb_build_object(game,jsonb_build_object('bestCs',cs)),
    'costume',jsonb_build_object('owned',array['costume-039','costume-041'],
      'equipped',jsonb_build_object('onepiece','costume-039','ornament','costume-041','private','costume-039')))
from (values (1,'솔잎',150,'kart',4790),(2,'모래',99,'kart',4512),(3,'단풍',250,'sweep',2012),(4,'새싹',31,'other',100)) v(i,nick,lv,game,cs);

do $$ begin
  assert (select array_agg(player_level order by player_level) = '{31,99,150,200}' from moryang_admin.player_ranking);
  assert (select player_exp=50 from moryang_admin.player_ranking where innkeeper='모래');
  assert (select player_exp=0 from moryang_admin.player_ranking where innkeeper='단풍');
  assert (select count(*)=2 from moryang_admin.challenge_bests where game_id='kart');
  assert (select count(*)=3 from moryang_admin.challenge_bests);
  assert not has_function_privilege('anon','public.moryang_rankings()','execute');
  assert not has_function_privilege('authenticated','moryang_admin.save_challenge_bests(uuid)','execute');
  assert not has_table_privilege('authenticated','moryang_admin.player_devices','select');
end $$;

set local role authenticated;
set local request.jwt.claim.sub='00000000-0000-4000-8000-000000000001';
do $$ begin
  assert (select outfit='{"onepiece":"costume-039","ornament":"costume-041"}' from public.moryang_rankings() where position=1);
  assert (select innkeeper='모래' and best_cs=4512 and not is_me from public.moryang_minigame_rankings('kart') where position=1);
  assert (select best_cs=4790 from public.moryang_minigame_rankings('kart') where is_me and position=2);
end $$;
rollback;
