-- 로컬 격리 DB 전용. 가상 두 기기와 미서명자, 개발판 기기를 모두 롤백한다.
begin;
insert into auth.users(id) select ('10000000-0000-4000-8000-00000000000'||n)::uuid from generate_series(1,4) n;
insert into public.moryang_dev_saves(user_id,revision,device,play_seconds,save_data)
select ('10000000-0000-4000-8000-00000000000'||n)::uuid,1,'computer',0,
  jsonb_build_object('archiveEdition',case when n=4 then 'dev' else 'public' end,
                     'innkeeper',(array['유자차','달그림자','','테스트'])[n],'inn',8)
from generate_series(1,4) n;
set local role authenticated;
do $$
declare r jsonb; k uuid:=gen_random_uuid();
begin
  if has_table_privilege(current_user,'moryang_chat.messages','select,insert,update,delete')
     or has_table_privilege(current_user,'public.moryang_chat_signal','insert,update,delete')
     or has_function_privilege('anon','public.moryang_community(bigint,text,uuid,text)','execute')
    then raise exception 'access'; end if;
  perform set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000003',true);
  if public.moryang_community()->>'status'<>'unsigned' or exists(select from public.moryang_chat_signal) then raise exception 'unsigned'; end if;
  perform set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000004',true);
  if public.moryang_community()->>'status'<>'unsigned' then raise exception 'dev'; end if;
  perform set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000001',true);
  if not exists(select from public.moryang_chat_signal) then raise exception 'signed'; end if;
  if public.moryang_community(null,'안녕',k,'달그림자')->>'status'<>'renamed' then raise exception 'spoof'; end if;
  if public.moryang_community(null,'   ',k,'유자차')->>'status'<>'invalid'
     or public.moryang_community(null,repeat('채',101),k,'유자차')->>'status'<>'invalid'
     or public.moryang_community(null,E'a\nb',k,'유자차')->>'status'<>'invalid'
     or public.moryang_community(null,U&'\200B',k,'유자차')->>'status'<>'invalid' then raise exception 'text'; end if;
  r:=public.moryang_community(null,repeat('채',100),k,'유자차');
  if r->>'status'<>'ok' or r->'messages'->-1->>'innkeeper'<>'유자차' then raise exception 'send'; end if;
  if r<>public.moryang_community(null,repeat('채',100),k,'유자차') then raise exception 'replay'; end if;
  if public.moryang_community(null,'또',gen_random_uuid(),'유자차')->>'status'<>'slow' then raise exception 'throttle'; end if;
  perform set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000002',true);
  if r<>public.moryang_community() or public.moryang_community((r->>'revision')::bigint) ? 'messages' then raise exception 'read'; end if;
  r:=public.moryang_community(null,'반가워요!',gen_random_uuid(),'달그림자');
  if r->'messages'->-1->>'body'<>'반가워요!' or (r->'messages'->-1)-'id'-'body'-'innkeeper'<>'{}'::jsonb then raise exception 'output'; end if;
  perform set_config('test.before_delete',r->>'revision',true);
end $$;
reset role;
delete from moryang_chat.messages where sender='10000000-0000-4000-8000-000000000002';
update public.moryang_dev_saves set revision=2,save_data=save_data||'{"innkeeper":"솔잎"}'::jsonb
 where user_id='10000000-0000-4000-8000-000000000002';
set local role authenticated;
do $$
declare r jsonb;
begin
  r:=public.moryang_community(current_setting('test.before_delete')::bigint);
  if not (r ? 'messages') or r->'messages'->-1->>'innkeeper'<>'유자차' then raise exception 'delete'; end if;
  r:=public.moryang_community(null,'이름 변경',gen_random_uuid(),'솔잎');
  if r->'messages'->-1->>'innkeeper' is distinct from '솔잎' then raise exception 'rename'; end if;
end $$;
reset role;
insert into moryang_chat.messages(sender,nonce,innkeeper,body)
 select gen_random_uuid(),gen_random_uuid(),'검사',i::text from generate_series(1,65)i;
set local role authenticated;
do $$
declare rows jsonb:=public.moryang_community()->'messages';
begin
 if jsonb_array_length(rows)<>60 or rows->0->>'body'<>'6' or rows->-1->>'body'<>'65' then raise exception 'order'; end if;
end $$;
rollback;
