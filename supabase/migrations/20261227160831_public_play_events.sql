-- Keep point-in-time samples and event counts separate. No additional public endpoint.
set local lock_timeout='2s';
create table moryang_admin.balance_events (
  user_id uuid not null,
  event_id uuid not null,
  revision bigint not null,
  ordinal integer not null,
  occurred_at timestamptz not null,
  kind text not null,
  reason text not null,
  amount integer not null,
  balance bigint,
  game text,
  grade text,
  site text,
  stage smallint,
  member text,
  primary key (user_id,event_id),
  foreign key (user_id,revision) references moryang_admin.balance_samples(user_id,revision) on delete cascade
);
create index balance_events_save on moryang_admin.balance_events(user_id,revision);
alter table moryang_admin.balance_events enable row level security;
revoke all on moryang_admin.balance_events from public,anon,authenticated;

-- This AFTER trigger sorts after observe_public_balance. Only process accepted signed public samples.
create function moryang_admin.collect_play_events() returns trigger
language plpgsql security definer set search_path='' as $$
begin
  if auth.uid() is distinct from new.user_id
    or new.save_data->>'archiveEdition' is distinct from 'public'
    or jsonb_typeof(new.save_data->'playEvents') is distinct from 'array'
    or not exists (select 1 from moryang_admin.balance_samples s
                   where s.user_id=new.user_id and s.revision=new.revision and not s.baseline)
  then return new; end if;

  insert into moryang_admin.balance_events
    (user_id,event_id,revision,ordinal,occurred_at,kind,reason,amount,balance,game,grade,site,stage,member)
  select new.user_id,(e->>'id')::uuid,new.revision,n,
    to_timestamp((e->>'at')::bigint / 1000.0),e->>'kind',e->>'reason',
    coalesce((e->>'amount')::int,0), (e->>'after')::bigint,
    case when e->>'kind'='mini' then e->>'game' end,
    case when e->>'kind'='mini' then e->>'grade' end,
    case when e->>'kind' in ('mana','battle') then e->>'site' end,
    case when e->>'kind' in ('mana','battle') then (e->>'stage')::smallint end,
    case when e->>'kind'='staff' then e->>'member' end
  from jsonb_array_elements(new.save_data->'playEvents') with ordinality as events(e,n)
  where n<=100 and e->>'id' ~ '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
    and e->>'at' ~ '^[1-9][0-9]{12}$'
    and coalesce(e->>'amount','0') ~ '^-?[0-9]{1,8}$'
    and coalesce(e->>'after','0') ~ '^[0-9]{1,16}$'
    and (e->>'kind' not in ('mana','battle') or
         (e->>'site' ~ '^[a-zA-Z0-9_-]{1,60}$' and e->>'stage' ~ '^[1-5]$'))
    and case e->>'kind'
      when 'session' then e->>'reason' in ('open','resume')
      when 'mini' then e->>'reason' in ('win','loss','quit')
        and e->>'game' in ('sweep','dance','cards','shisen','archery','kart')
        and e->>'grade' in ('일반','희귀','레어','고급','영웅')
      when 'battle' then e->>'reason' in ('start','win','loss','quit')
      when 'mana' then e->>'reason' in ('summon','ticket','regen','turn','clear','retry','staff')
      when 'ticket' then e->>'reason' in ('buy','costume','pieces','rename','gift','battle','staff','mana',
        'hp','crop','inn','board','farm','spring','sauna','restaurant','cooking','cooking2')
      when 'staff' then e->>'reason' in ('hire','repeat','xp','evolve','join','leave')
        and e->>'member' ~ '^[a-zA-Z0-9_-]{1,40}$'
      else false end
  on conflict (user_id,event_id) do nothing;
  return new;
exception when others then
  -- Analytics must never reject a player's save or log the payload.
  raise warning 'play event sampling skipped, SQLSTATE %',sqlstate;
  return new;
end $$;
revoke all on function moryang_admin.collect_play_events() from public,anon,authenticated;
create trigger record_public_play_events after insert or update of save_data on public.moryang_dev_saves
for each row when (new.save_data ? 'playEvents') execute function moryang_admin.collect_play_events();

create view moryang_admin.play_daily with (security_invoker=true) as
with events as (
  select p.player_group,(e.occurred_at at time zone 'Asia/Seoul')::date kst_day,
         e.kind,e.reason,e.amount
  from moryang_admin.balance_events e join moryang_admin.player_devices p using(user_id)
), totals as (
  select player_group,kst_day,
    count(*) filter(where kind='session' and reason='open') as opens,
    count(*) filter(where kind='session' and reason='resume') as resumes,
    count(*) filter(where kind='mini' and reason='win') as mini_wins,
    count(*) filter(where kind='mini' and reason='loss') as mini_losses,
    count(*) filter(where kind='mini' and reason='quit') as mini_quits,
    sum(case when kind='mini' and reason='win' then amount else 0 end) as mini_xp,
    count(*) filter(where kind='battle' and reason='start') as battle_starts,
    count(*) filter(where kind='battle' and reason='win') as battle_wins,
    count(*) filter(where kind='battle' and reason='loss') as battle_losses,
    count(*) filter(where kind='battle' and reason='quit') as battle_quits,
    sum(case when kind='battle' and reason='win' then amount else 0 end) as battle_xp,
    count(*) filter(where kind='mana' and reason='summon') as mana_spends,
    count(*) filter(where kind='mana' and reason='ticket') as mana_refills,
    sum(case when kind='mana' and reason='ticket' then amount else 0 end) as mana_from_tickets,
    sum(case when kind='mana' and reason='regen' then amount else 0 end) as mana_regenerated,
    sum(case when kind='mana' and reason in ('clear','turn','staff') then amount else 0 end) as mana_rewards,
    sum(case when kind='ticket' and amount>0 then amount else 0 end) as tickets_gained,
    sum(case when kind='ticket' and amount<0 then -amount else 0 end) as tickets_spent,
    count(*) filter(where kind='staff' and reason in ('hire','repeat')) as staff_draws
  from events group by player_group,kst_day
)
select * from moryang_admin.balance_daily full join totals using(player_group,kst_day);
revoke all on moryang_admin.play_daily from public,anon,authenticated;
