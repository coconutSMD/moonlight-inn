begin;
create or replace view moryang_admin.player_ranking with (security_invoker=true) as
select rank() over (order by player_level desc, inn_level desc, player_exp desc) as position,
  user_id, innkeeper, player_level, player_exp, inn_level
from moryang_admin.player_stats;

revoke all on moryang_admin.player_ranking from public, anon, authenticated;
comment on view moryang_admin.player_ranking is '운영자 전용. 랭킹 화면에는 순위, 주인장, 플레이어 레벨, 여관 레벨만 표시한다.';
commit;
