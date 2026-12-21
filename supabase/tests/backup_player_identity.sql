-- psql -v ON_ERROR_STOP=1, local empty database only, after all migrations.
begin;
set local plpgsql.check_asserts=on;
do $$ begin
  if exists (select from public.moryang_dev_saves) or exists (select from moryang_admin.initial_accounts)
    then raise exception 'Only run on empty test databases'; end if;
end $$;

insert into auth.users(id) select ('00000000-0000-4000-8000-'||lpad(i::text,12,'0'))::uuid
from generate_series(1,12) i;
insert into moryang_admin.initial_accounts
  select id, false from auth.users where id='00000000-0000-4000-8000-000000000010';
insert into public.moryang_dev_saves(user_id,revision,device,play_seconds,updated_at,save_data)
select ('00000000-0000-4000-8000-'||lpad(i::text,12,'0'))::uuid, 1, device, i*10,
  '2026-12-01'::timestamptz + i*interval '1 minute',
  jsonb_strip_nulls(jsonb_build_object('innkeeper',nick,'archiveEdition',edition,'inn',inn,
    'playerId',player_id,'gold',i,'keeper',jsonb_build_object('lv',lv,'exp',xp,'expScale',2,
    'since',20500,'hpUps',hp),'costume',jsonb_build_object('owned',array['costume-001'],
      'equipped',jsonb_build_object('top','costume-001','hat','costume-999','private','costume-001'))))
from (values
  (1,'솔잎','computer',21,6,90,null,'11221122112211221122','public'),
  (2,'솔잎','iPad',22,6,0,null,'112211221122112211221','public'),
  (3,'모래','computer',21,7,10,repeat('c',32),'1','public'),
  (4,'단풍','computer',18,5,10,repeat('a',32),'2','public'),
  (5,'단풍','iPad',18,4,50,repeat('a',32),'2','public'),
  (6,'단풍','iPad',18,5,10,repeat('b',32),'2','public'),
  (7,'동명','computer',17,3,0,null,'1122112211221122','public'),
  (8,'동명','iPad',17,3,0,null,'1122112211221121','public'),
  (9,'연습','computer',99,7,0,repeat('a',32),'2','dev'),
  (10,'제외','computer',99,7,0,repeat('a',32),'2','public'),
  (11,' ','computer',99,7,0,null,'2','public'),
  (12,'새싹','computer',1,1,0,'invalid','2','public')
) v(i,nick,device,lv,inn,xp,player_id,hp,edition);

do $$ begin
  assert (select count(*)=8 from moryang_admin.player_stats);
  assert (select count(*)=2 from moryang_admin.player_stats where innkeeper='솔잎');
  assert (select count(*)=2 from moryang_admin.player_stats where innkeeper='단풍');
  assert (select count(*)=1 from moryang_admin.player_stats where innkeeper='단풍'
    and gold=4 and inn_level=5 and player_exp=10 and play_seconds=90 and device='iPad'
    and updated_at='2026-12-01 00:05:00+00'::timestamptz);
  begin
    perform moryang_admin.link_legacy_transfer('동명');
    raise exception using errcode='22000', message='unsafe merge';
  exception when raise_exception then null; end;
  assert not exists(select from moryang_admin.legacy_transfers);
  perform moryang_admin.link_legacy_transfer('솔잎');
  assert (select count(*)=7 from moryang_admin.player_stats);
  assert (select count(*)=2 from public.moryang_dev_saves where innkeeper='솔잎');
  assert (select count(*)=1 from moryang_admin.player_ranking where innkeeper='솔잎' and position=1 and player_level=22);
  assert (select count(*)=2 from moryang_admin.player_ranking where position=3);
  assert (select count(*)=2 from moryang_admin.player_ranking where position=5);
  assert not has_function_privilege('anon','public.moryang_rankings()','execute');
  assert not has_function_privilege('authenticated','moryang_admin.link_legacy_transfer(text)','execute');
  assert not has_table_privilege('authenticated','moryang_admin.player_devices','select');
end $$;

set local role authenticated;
set local request.jwt.claim.sub='00000000-0000-4000-8000-000000000001';
do $$ begin
  assert (select count(*)=1 from public.moryang_dev_saves);
  assert (select count(*)=7 from public.moryang_rankings());
  assert (select count(*)=1 from public.moryang_rankings() where is_me);
  assert (select is_me and not tied and player_level=22 and outfit='{"top":"costume-001"}'
          from public.moryang_rankings() where position=1);
  assert (select bool_and(tied) from public.moryang_rankings() where position=3);
  assert (select count(*)=3 from public.moryang_rankings() where outfit<>'{}');
  assert not exists(select from public.moryang_rankings() r
    where to_jsonb(r) ?| array['user_id','player_group','playerId','player_exp','device','save_data']);
end $$;
-- Existing PC uploads later but has lower progress. Its new random key is bound once.
update public.moryang_dev_saves set revision=2, save_data=save_data||jsonb_build_object('playerId',repeat('d',32));
set local request.jwt.claim.sub='00000000-0000-4000-8000-000000000002';
update public.moryang_dev_saves set revision=2, save_data=save_data||jsonb_build_object('playerId',repeat('e',32));
do $$ begin
  assert (select count(*)=1 from public.moryang_rankings() where innkeeper='솔잎');
  assert (select position=1 and player_level=22 from public.moryang_rankings() where is_me);
end $$;
set local request.jwt.claim.sub='00000000-0000-4000-8000-000000000010';
do $$ begin assert not exists(select from public.moryang_rankings()); end $$;
set local request.jwt.claim.sub='00000000-0000-4000-8000-000000000005';
do $$ begin
  assert (select count(*)=1 from public.moryang_rankings() where is_me and tied and position=3);
end $$;
reset role;
-- Another device inherits the transfer. A new game on the old PC separates again.
update public.moryang_dev_saves set revision=3,
  save_data=jsonb_set((select save_data from public.moryang_dev_saves where innkeeper='솔잎' and device='computer'),
    '{keeper,lv}','23') where innkeeper='새싹';
update public.moryang_dev_saves set revision=3,
  save_data=save_data||jsonb_build_object('playerId',repeat('f',32),'innkeeper','독립')
  where innkeeper='솔잎' and device='computer';
do $$ begin
  assert (select count(*)=1 from moryang_admin.player_stats where innkeeper='솔잎');
  assert (select player_level=23 from moryang_admin.player_stats where innkeeper='솔잎');
  assert (select count(*)=1 from moryang_admin.player_stats where innkeeper='독립');
  assert (select count(*)=2 from moryang_admin.player_stats where innkeeper='동명');
  assert (select count(*)=12 from public.moryang_dev_saves);
end $$;
rollback;
