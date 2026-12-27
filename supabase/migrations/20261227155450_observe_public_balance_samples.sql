set local lock_timeout = '2s';
create table moryang_admin.balance_samples (
  user_id uuid not null references auth.users(id) on delete cascade,
  revision bigint not null, observed_at timestamptz not null, baseline boolean not null,
  play_seconds bigint not null, inn_level integer, data jsonb not null,
  primary key(user_id,revision)
);
alter table moryang_admin.balance_samples enable row level security;
revoke all on moryang_admin.balance_samples from public,anon,authenticated;
create function moryang_admin.balance_fields(d jsonb) returns jsonb language sql immutable set search_path='' as $$
with a as (select d->'battle' b,d->'keeper' k,d->'staff' roster)
select jsonb_strip_nulls(jsonb_build_object(
'ver',case when d->>'archiveVersion' ~ '^[0-9.]{1,20}$' then d->>'archiveVersion' end,
'opened',case when k->>'since' ~ '^[0-9]{1,7}$' then (k->>'since')::int end,
'lv',case when k->>'lv' ~ '^[0-9]{1,3}$' then (k->>'lv')::int end,
'xp',case when k->>'exp' ~ '^[0-9]{1,9}$' then (k->>'exp')::int end,
'hp',case when k->>'hp' ~ '^[0-9]{1,5}$' then (k->>'hp')::int end,
'tickets',case when d->>'innTickets' ~ '^[0-9]{1,10}$' then (d->>'innTickets')::bigint end,
'mini',case when d#>>'{adventureRun,grade}' in ('일반','희귀','레어','고급','영웅') then d#>>'{adventureRun,grade}' end,
'site',case when b->>'site' ~ '^[a-zA-Z0-9_-]{1,60}$' then b->>'site' end,
'stage',case when b->>'stage' ~ '^[1-5]$' then (b->>'stage')::int end,
'phase',case when b->>'phase' in ('ready','player','enemy','casting','lost','won','choice','done') then b->>'phase' end,
'mana',case when b->>'mana' ~ '^[0-9]{1,5}$' then (b->>'mana')::int end,
'summons',case when b->>'turnSummons' ~ '^[0-9]{1,3}$' then (b->>'turnSummons')::int end,
'progress',(select coalesce(sum(v::int),0) from jsonb_each_text(case when jsonb_typeof(b->'cleared')='object' then b->'cleared' else '{}'::jsonb end) x(id,v) where v ~ '^[0-5]$'),
'staff',(select jsonb_object_agg(id,jsonb_build_array(case when v->>'star' ~ '^[1-3]$' then (v->>'star')::int end,case when v->>'xp' ~ '^\d{1,8}$' then (v->>'xp')::int end,case when v->>'pieces' ~ '^\d{1,8}$' then (v->>'pieces')::int end))
from jsonb_each(case when jsonb_typeof(roster)='object' then roster else '{}'::jsonb end) x(id,v) where id ~ '^[a-zA-Z0-9_-]{1,40}$' and v ? 'star'),
'crew',(select jsonb_agg(id order by n) from jsonb_array_elements_text(case when jsonb_typeof(b->'crew')='array' then b->'crew' else '[]'::jsonb end) with ordinality x(id,n) where n<=4 and id ~ '^[a-zA-Z0-9_-]{1,40}$')
)) from a
$$;
revoke all on function moryang_admin.balance_fields(jsonb) from public,anon,authenticated;
create function moryang_admin.observe_balance() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if new.save_data->>'archiveEdition' is distinct from 'public' or nullif(btrim(new.innkeeper),'') is null or exists(select 1 from moryang_admin.initial_accounts i where i.user_id=new.user_id and i.included=false) then return new; end if;
 insert into moryang_admin.balance_samples values(new.user_id,new.revision,statement_timestamp(),false,new.play_seconds,new.inn_level,moryang_admin.balance_fields(new.save_data)) on conflict do nothing;
 return new;
exception when others then
 raise warning 'balance sampling skipped, SQLSTATE %',sqlstate;
 return new;
end $$;
revoke all on function moryang_admin.observe_balance() from public,anon,authenticated;
create trigger observe_public_balance after insert or update of save_data on public.moryang_dev_saves for each row execute function moryang_admin.observe_balance();
insert into moryang_admin.balance_samples
select s.user_id,s.revision,s.updated_at,true,s.play_seconds,s.inn_level,moryang_admin.balance_fields(s.save_data)
from public.moryang_dev_saves s join moryang_admin.player_devices p using(user_id)
on conflict do nothing;
create view moryang_admin.balance_daily with (security_invoker=true) as
with changes as (
select s.*, greatest(0,s.play_seconds-coalesce(lag(s.play_seconds) over w,0)) play_delta,
lag(data) over w prev from moryang_admin.balance_samples s
window w as (partition by s.user_id order by s.revision)
), visible as (
select d.player_group,c.*,(observed_at at time zone 'Asia/Seoul')::date kst_day from changes c join moryang_admin.player_devices d using(user_id) where not baseline
), gaps as (
select v.*,observed_at-lag(observed_at) over(partition by player_group,kst_day order by observed_at,user_id,revision) gap from visible v
)
select player_group,kst_day,count(*) samples,count(*) filter(where gap is null or gap>=interval '30 minutes') visits_est,
sum(play_delta) synced_seconds,min(observed_at) first_sync,max(observed_at) last_sync,
max(inn_level) peak_inn,max((data->>'lv')::int) peak_lv,max((data->>'progress')::int) peak_stages,
count(*) filter(where data->>'phase'='lost' and prev->>'phase' is distinct from 'lost') lost_seen,
count(*) filter(where data ? 'mini' and not (prev ? 'mini')) mini_seen,
min((data->>'mana')::int) min_mana,max((data->>'mana')::int) max_mana
from gaps group by player_group,kst_day;
revoke all on moryang_admin.balance_daily from public,anon,authenticated;
