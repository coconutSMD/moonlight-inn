-- 공개판 서명자만 참여하는 자영업 커뮤니티. 게임 저장, 통계, 기기 연동은 건드리지 않는다.
create schema moryang_chat;
revoke all on schema moryang_chat from public, anon, authenticated;
grant usage on schema moryang_chat to authenticated;

create table moryang_chat.messages (
  id bigint generated always as identity primary key,
  sender uuid not null,
  nonce uuid not null,
  innkeeper text not null check (char_length(innkeeper) between 1 and 10),
  body text not null check (char_length(body) between 1 and 100),
  sent_at timestamptz not null default clock_timestamp(),
  unique(sender, nonce)
);
create index messages_sender_time on moryang_chat.messages(sender, sent_at desc);
alter table moryang_chat.messages enable row level security;
revoke all on moryang_chat.messages from public, anon, authenticated;
revoke all on sequence moryang_chat.messages_id_seq from public, anon, authenticated;

-- 실시간 전송에는 갱신 번호만 담는다. 원문과 익명 계정 식별자는 발행하지 않는다.
create table public.moryang_chat_signal (
  room smallint primary key check (room=1),
  revision bigint not null default 0
);
insert into public.moryang_chat_signal(room) values (1);
alter table public.moryang_chat_signal enable row level security;
revoke all on public.moryang_chat_signal from public, anon, authenticated;
grant select on public.moryang_chat_signal to authenticated;
create policy signed_public_inn on public.moryang_chat_signal for select to authenticated using (
  exists(select 1 from public.moryang_dev_saves s where s.user_id=(select auth.uid())
    and s.save_data->>'archiveEdition'='public' and length(btrim(s.innkeeper)) between 1 and 10)
);
alter publication supabase_realtime add table public.moryang_chat_signal;

create function moryang_chat.changed() returns trigger
language plpgsql security invoker set search_path='' as $$
begin
  update public.moryang_chat_signal set revision=revision+1 where room=1;
  return null;
end
$$;
revoke all on function moryang_chat.changed() from public, anon, authenticated;
create trigger community_changed after insert or update or delete on moryang_chat.messages
  for each statement execute function moryang_chat.changed();

-- 조회 및 전송 모두 서버에 저장된 본인 숙박부를 확인한다. 다른 계정의 저장은 읽지 않는다.
create function moryang_chat.exchange(p_seen bigint, p_text text, p_nonce uuid, p_expected text)
returns jsonb language plpgsql security definer set search_path='' as $$
declare
  who uuid := auth.uid();
  nick text;
  msg text;
  rev bigint;
  items jsonb;
begin
  if who is null then raise insufficient_privilege; end if;
  select btrim(s.innkeeper) into nick from public.moryang_dev_saves s
   where s.user_id=who and s.save_data->>'archiveEdition'='public';
  if nick is null or length(nick) not between 1 and 10 or nick ~ '[[:cntrl:]]' then
    return '{"status":"unsigned"}'::jsonb;
  end if;
  if p_text is not null or p_nonce is not null then
    if p_expected is distinct from nick then return '{"status":"renamed"}'::jsonb; end if;
    msg := btrim(p_text, E' \t\r\n');
    if p_nonce is null or msg is null or length(msg) not between 1 and 100
       or msg ~ '[[:cntrl:]]' or msg !~ U&'[^[:space:]\200B\200C\200D\FEFF\3000]' then
      return '{"status":"invalid"}'::jsonb;
    end if;
    -- 같은 기기의 동시 요청을 직렬화한다. 전송 응답을 놓쳐도 재시도는 한 번만 기록한다.
    perform pg_advisory_xact_lock(hashtextextended(who::text, 4921));
    if not exists(select from moryang_chat.messages where sender=who and nonce=p_nonce) then
      if exists(select from moryang_chat.messages where sender=who
                and sent_at > clock_timestamp()-interval '2 seconds') then
        return '{"status":"slow"}'::jsonb;
      end if;
      insert into moryang_chat.messages(sender,nonce,innkeeper,body) values (who,p_nonce,nick,msg);
    end if;
  end if;
  select revision into rev from public.moryang_chat_signal where room=1;
  if p_seen=rev and p_text is null then
    return jsonb_build_object('status','ok','revision',rev);
  end if;
  select coalesce(jsonb_agg(to_jsonb(m) order by id),'[]'::jsonb) into items from (
    select id,innkeeper,body from moryang_chat.messages order by id desc limit 60
  ) m;
  return jsonb_build_object('status','ok','revision',rev,'messages',items);
end
$$;
revoke all on function moryang_chat.exchange(bigint,text,uuid,text) from public, anon, authenticated;
grant execute on function moryang_chat.exchange(bigint,text,uuid,text) to authenticated;

create function public.moryang_community(p_seen bigint default null, p_text text default null,
                                         p_nonce uuid default null, p_expected text default null)
returns jsonb language sql security invoker set search_path='' as $$
  select moryang_chat.exchange(p_seen,p_text,p_nonce,p_expected)
$$;
revoke all on function public.moryang_community(bigint,text,uuid,text) from public, anon, authenticated;
grant execute on function public.moryang_community(bigint,text,uuid,text) to authenticated;
