-- 가입 없는 기기 연동. 기존 저장과 랭킹 테이블은 그대로 둔다.
begin;
create schema inn_sync;
revoke all on schema inn_sync from public, anon, authenticated;
create table inn_sync.games (
  id uuid primary key default gen_random_uuid(),
  revision bigint not null default 1,
  snapshot jsonb not null,
  writer uuid not null,
  holder uuid,
  lease uuid,
  deadline timestamptz,
  requested_by uuid,
  requested_at timestamptz,
  invite bytea unique,
  expires timestamptz
);
create table inn_sync.devices (
  uid uuid primary key references auth.users(id) on delete cascade,
  game uuid not null references inn_sync.games(id) on delete cascade
);
create index devices_game_idx on inn_sync.devices(game);
alter table inn_sync.games enable row level security;
alter table inn_sync.devices enable row level security;
revoke all on all tables in schema inn_sync from public, anon, authenticated;

-- 인증된 기기만 호출. playerId, 닉네임, 저장 파일로는 접근 권한을 얻지 못한다.
create function public.moryang_device_sync(
  op text, ticket text default null, token uuid default null,
  expected bigint default null, payload jsonb default null
) returns jsonb language plpgsql security definer set search_path='' as $$
declare
  me uuid := auth.uid();
  gid uuid;
  g inn_sync.games%rowtype;
  code text;
  result jsonb;
  invalid constant jsonb := '{"status":"invalid"}';
begin
  if me is null then raise exception 'sign in required' using errcode='42501'; end if;
  if op is null or op not in ('issue','preview','join','open','poll','save','close','cancel','unlink') then return invalid; end if;
  -- Serialize first-time enrollment even when there is no device row yet.
  perform pg_advisory_xact_lock(hashtextextended(me::text, 92073));
  select game into gid from inn_sync.devices where uid=me;
  if op in ('issue','save','close','unlink') then
    if payload is null or jsonb_typeof(payload)<>'object'
       or payload->>'archiveEdition' is distinct from 'public'
       or payload->>'season' is distinct from '1' or payload->>'v' is distinct from '1'
       or coalesce(payload->>'innkeeper','')='' or payload ? 'quickTimers'
       or jsonb_typeof(payload->'heroes') is distinct from 'object'
       or jsonb_typeof(payload->'parties') is distinct from 'array'
       or jsonb_typeof(payload->'lastSeen') is distinct from 'number'
       or jsonb_typeof(payload->'saveSerial') is distinct from 'number'
       or coalesce(payload->>'playerId','') !~ '^[a-f0-9]{32}$' then return invalid; end if;
  end if;
  if op in ('preview','join') then
    if gid is not null then return '{"status":"linked"}'; end if;
    if ticket is null or ticket !~ '^[0-9a-f]{20}$' then return invalid; end if;
    select * into g from inn_sync.games
     where invite=sha256(convert_to(ticket,'UTF8')) for update;
    if not found or g.expires<=clock_timestamp() then return invalid; end if;
    if op='preview' then
      return jsonb_build_object('status','ok','revision',g.revision,
        'name',left(g.snapshot->>'innkeeper',32),'inn',g.snapshot->'inn',
        'gold',g.snapshot->'gold','at',g.snapshot->'lastSeen');
    end if;
    -- The code identifies a single game, even while the source keeps autosaving.
    if expected is null or expected<1 or expected>g.revision then return invalid; end if;
  elsif gid is null then
    if op<>'issue' then return '{"status":"unlinked"}'; end if;
    if token is not null or expected is not null then return invalid; end if;
    insert into inn_sync.games(snapshot,writer) values(payload,me) returning * into g;
    insert into inn_sync.devices values(me,g.id);
  else
    select * into strict g from inn_sync.games where id=gid for update;
    if op<>'open' then
      if g.holder is distinct from me or g.lease is null or token is distinct from g.lease
         or g.deadline<=clock_timestamp() then return '{"status":"lost"}'; end if;
      if expected is distinct from g.revision then return '{"status":"changed"}'; end if;
      if op='poll' then
        return jsonb_build_object('status','ok','handoff',
          coalesce(g.requested_at>clock_timestamp()-interval '30 seconds',false));
      end if;
      if op='cancel' then
        update inn_sync.games set invite=null,expires=null,requested_at=null,requested_by=null where id=gid;
        return '{"status":"ok"}';
      end if;
      if payload->>'playerId' is distinct from g.snapshot->>'playerId' then return invalid; end if;
      update inn_sync.games set snapshot=payload,writer=me,revision=revision+1
        where id=gid returning * into g;
    end if;
  end if;
  if op in ('open','join') then
    -- Reserve the handoff for one requester. Give a live writer time to flush.
    if g.requested_at>clock_timestamp()-interval '30 seconds' and g.requested_by<>me then
      return '{"status":"busy"}';
    end if;
    if g.deadline>clock_timestamp() and g.holder<>me then
      if g.requested_by is distinct from me or g.requested_at<=clock_timestamp()-interval '30 seconds' then
        update inn_sync.games set requested_by=me,requested_at=clock_timestamp() where id=g.id;
        return '{"status":"waiting"}';
      end if;
      if g.requested_at>clock_timestamp()-interval '10 seconds' then return '{"status":"waiting"}'; end if;
    end if;
    if op='join' then
      insert into inn_sync.devices values(me,g.id);
      update inn_sync.games set invite=null,expires=null where id=g.id;
    end if;
    update inn_sync.games set requested_by=null,requested_at=null where id=g.id;
  end if;
  result=jsonb_build_object('status','ok','revision',g.revision,'mine',g.writer=me);
  if op in ('close','unlink') then
    update inn_sync.games set holder=null,lease=null,deadline=null where id=g.id;
    if op='unlink' then
      delete from inn_sync.devices where uid=me;
      update inn_sync.games set invite=null,expires=null where id=g.id;
      delete from inn_sync.games where id=g.id and not exists(select 1 from inn_sync.devices where game=g.id);
    end if;
    return result;
  end if;
  if op in ('open','join') then result=result||jsonb_build_object('save',g.snapshot); end if;
  if op='issue' then
    -- Random 80-bit one-time secret. Store only its digest.
    code=left(replace(gen_random_uuid()::text,'-',''),12)||left(replace(gen_random_uuid()::text,'-',''),8);
    update inn_sync.games set requested_by=null,requested_at=null,invite=sha256(convert_to(code,'UTF8')),expires=clock_timestamp()+interval '10 minutes'
      where id=g.id;
    result=result||jsonb_build_object('ticket',code);
  end if;
  if op in ('join','open') or g.lease is null then g.lease=gen_random_uuid(); end if;
  update inn_sync.games set holder=me,lease=g.lease,deadline=clock_timestamp()+interval '75 seconds' where id=g.id;
  return result||jsonb_build_object('token',g.lease);
end;
$$;
revoke all on function public.moryang_device_sync(text,text,uuid,bigint,jsonb) from public,anon,authenticated;
grant execute on function public.moryang_device_sync(text,text,uuid,bigint,jsonb) to authenticated;
commit;
