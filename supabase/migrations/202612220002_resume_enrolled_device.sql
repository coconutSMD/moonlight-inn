-- 이미 연결된 기기에서 브라우저의 연동 표시만 없을 때 최초 설정을 재시도할 수 있다.
-- 연결된 본인이라는 상태만 알린다. 저장과 접속권은 기존 open 절차로만 돌려준다.
-- 기존 RPC의 서명·권한·나머지 검사를 유지한다.
do $migration$
declare
  rpc regprocedure := 'public.moryang_device_sync(text,text,uuid,bigint,jsonb)'::regprocedure;
  definition text := pg_get_functiondef(rpc);
  anchor text := $anchor$  if op in ('issue','request') then$anchor$;
  recovery text := $guard$  if op='issue' and gid is not null and token is null and expected is null then
    return '{"status":"linked"}';
  end if;
$guard$;
begin
  if position(recovery in definition)>0 then return; end if;
  if array_length(string_to_array(definition,anchor),1)<>2
     or position('select game into gid from inn_sync.devices where uid=me;' in definition)=0 then
    raise exception 'Review device sync before applying this migration';
  end if;
  execute replace(definition,anchor,recovery||anchor);
end $migration$;
