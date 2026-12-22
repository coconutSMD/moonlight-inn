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
  requested_at timestamptz
);
create table inn_sync.devices (
  uid uuid primary key references auth.users(id) on delete cascade,
  game uuid not null references inn_sync.games(id) on delete cascade
);
create index devices_game_idx on inn_sync.devices(game);
-- PIN은 여관을 찾기 위한 값이다. 승인된 요청과 익명 계정이 모두 맞아야 연결한다.
create table inn_sync.invites (
  game uuid primary key references inn_sync.games(id) on delete cascade,
  issuer uuid not null references auth.users(id) on delete cascade,
  pin_hash bytea not null unique,
  expires timestamptz not null,
  requester uuid unique references auth.users(id) on delete cascade,
  request_id uuid unique,
  approved boolean not null default false
);
create index invites_issuer_idx on inn_sync.invites(issuer);
create table inn_sync.failures (
  uid uuid primary key references auth.users(id) on delete cascade,
  attempts int not null,
  until_at timestamptz not null
);
alter table inn_sync.invites enable row level security;
alter table inn_sync.failures enable row level security;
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
  pin bytea;
  inv inn_sync.invites%rowtype;
  result jsonb;
  invalid constant jsonb := '{"status":"invalid"}';
begin
  if me is null then raise exception 'sign in required' using errcode='42501'; end if;
  if op is null or op not in ('issue','request','wait','withdraw','approve','reject','join','open','poll','save','close','cancel','unlink') then return invalid; end if;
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
  if op in ('issue','request') then
    if ticket is null or ticket !~ '^[0-9]{6}$' then return invalid; end if;
    if exists(select 1 from inn_sync.failures where uid=me and attempts>=5 and until_at>clock_timestamp())
       then return '{"status":"limited"}'; end if;
    pin:=sha256(convert_to(ticket,'UTF8'));
    -- Serialize reservations of the same PIN, including a leading zero.
    perform pg_advisory_xact_lock(92074,ticket::int);
    delete from inn_sync.invites where (pin_hash=pin or requester=me) and expires<=clock_timestamp();
    insert into inn_sync.failures as f values(me,1,clock_timestamp()+interval '60 seconds')
      on conflict(uid) do update set attempts=case when f.until_at>clock_timestamp() then f.attempts+1 else 1 end,
        until_at=excluded.until_at;
    if op='issue' and exists(select 1 from inn_sync.invites where pin_hash=pin)
       then return '{"status":"taken"}'; end if;
    if op='request' then
      if gid is not null then return '{"status":"linked"}'; end if;
      -- Re-entering the same code in the requesting browser resumes approval after a reload.
      select * into inv from inn_sync.invites where requester=me;
      if found then
        if inv.pin_hash<>pin then return '{"status":"pending"}'; end if;
        delete from inn_sync.failures where uid=me;
        return jsonb_build_object('status','ok','request',inv.request_id);
      end if;
      update inn_sync.invites set requester=me,request_id=gen_random_uuid()
        where pin_hash=pin and requester is null and expires>clock_timestamp() returning * into inv;
      if not found then return invalid; end if;
      delete from inn_sync.failures where uid=me;
      return jsonb_build_object('status','ok','request',inv.request_id);
    end if;
  end if;
  if op in ('wait','withdraw','join') then
    if gid is not null then return '{"status":"linked"}'; end if;
    select * into inv from inn_sync.invites where requester=me and request_id::text=ticket and expires>clock_timestamp();
    if not found then return invalid; end if;
    if op='withdraw' then
      delete from inn_sync.invites where requester=me and request_id=inv.request_id;
      return '{"status":"ok"}';
    end if;
    if not inv.approved then return '{"status":"pending"}'; end if;
    select * into g from inn_sync.games where id=inv.game for update;
    if not found then return invalid; end if;
    -- Recheck under lock after any concurrent cancellation or code replacement.
    perform 1 from inn_sync.invites where game=g.id and requester=me and request_id::text=ticket
      and approved and expires>clock_timestamp() for update;
    if not found then return invalid; end if;
    if op='wait' then
      return jsonb_build_object('status','ok','revision',g.revision,
        'name',left(g.snapshot->>'innkeeper',32),'inn',g.snapshot->'inn',
        'gold',g.snapshot->'gold','at',g.snapshot->'lastSeen');
    end if;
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
        select * into inv from inn_sync.invites where game=gid and issuer=me and expires>clock_timestamp();
        return jsonb_build_object('status','ok','handoff',
          coalesce(g.requested_at>clock_timestamp()-interval '30 seconds',false),
          'active',inv.game is not null,'request',case when not inv.approved then inv.request_id end);
      end if;
      if op in ('approve','reject') then
        if op='approve' then
          update inn_sync.invites set approved=true where game=gid and issuer=me and request_id::text=ticket
            and not approved and expires>clock_timestamp();
        else
          delete from inn_sync.invites where game=gid and issuer=me and request_id::text=ticket and not approved;
        end if;
        if not found then return invalid; end if;
        return '{"status":"ok"}';
      end if;
      if op='cancel' then
        delete from inn_sync.invites where game=gid and issuer=me;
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
      delete from inn_sync.invites where game=g.id;
    end if;
    update inn_sync.games set requested_by=null,requested_at=null where id=g.id;
  end if;
  result=jsonb_build_object('status','ok','revision',g.revision,'mine',g.writer=me);
  if op in ('close','unlink') then
    update inn_sync.games set holder=null,lease=null,deadline=null where id=g.id;
    if op='unlink' then
      delete from inn_sync.devices where uid=me;
      delete from inn_sync.invites where game=g.id;
      delete from inn_sync.games where id=g.id and not exists(select 1 from inn_sync.devices where game=g.id);
    end if;
    return result;
  end if;
  if op in ('open','join') then result=result||jsonb_build_object('save',g.snapshot); end if;
  if op='issue' then
    delete from inn_sync.invites where game=g.id;
    insert into inn_sync.invites(game,issuer,pin_hash,expires)
      values(g.id,me,pin,clock_timestamp()+interval '10 minutes');
    delete from inn_sync.failures where uid=me;
  end if;
  if op in ('join','open') or g.lease is null then g.lease=gen_random_uuid(); end if;
  update inn_sync.games set holder=me,lease=g.lease,deadline=clock_timestamp()+interval '75 seconds' where id=g.id;
  return result||jsonb_build_object('token',g.lease);
end;
$$;
revoke all on function public.moryang_device_sync(text,text,uuid,bigint,jsonb) from public,anon,authenticated;
grant execute on function public.moryang_device_sync(text,text,uuid,bigint,jsonb) to authenticated;
commit;
