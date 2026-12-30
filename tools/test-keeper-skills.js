// 실제 개발판의 소환·합성·책장·정산·저장 경로를 통과하는 주인 스킬 회귀 시험.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');
function load(file){
  const src=fs.readFileSync(path.join(root,file),'utf8').split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
  return new Function(src+"\nconst GAME_VERSION=DEV_VERSION;return {newState,newBattle,normalize,battleValid,battleStart,battleSummon,battleMove,battleQueue,battleUse,battlePass,battleMonsterTurn,battleEarn,battleLose,battleProceed,battleChoose,battleOffer,BATTLE_SKILL,BATTLE_SITES,keeperStats,keeperFrom,battleMonster,restoreEncounter,staffRound,staffStrike,keeperStrike,monsterAction,keeperEffectValue};")();
}
const g=load(process.argv[2]||'dev/index.html'),sites=g.BATTLE_SITES;
const publicLogic=fs.readFileSync(path.join(root,'index.html'),'utf8').split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
assert.equal(new Function(publicLogic+'\nreturn BATTLE_SKILLS.length;')(),31);
const table={
  wound:[1.5,3,5,8,12],drain:[10,12,15,18,20],glare:[20,30,40,50,60],
  opening:[3,6,10,16,24],brace:[30,40,50,60,70],thorns:[1.3,2.6,4.3,6.8,10],
  soup:[8,13,19,26,34],expose:[12,15,18,21,25],dispirit:[2.9,5.8,9.5,15,22]
};
function fight(ids,site=18,crew=[]){
  const s=g.newState();s.inn=6;s.keeper=g.keeperFrom({lv:45});s.battle=g.newBattle();
  const b=s.battle;b.site=sites[site].id;b.stage=5;b.hp=g.keeperStats(s.keeper).hp;b.skills=ids;
  if(site>=18)for(const f of sites.slice(0,18))b.cleared[f.id]=5;
  b.crew=crew;for(const id of crew)s.staff[id]={xp:99000,star:1,pieces:0};
  assert(g.battleStart(s));return s;
}
const floor=x=>Math.floor(x+1e-8);
const stat=s=>g.keeperStats(s.keeper);
function cast(s,spells){
  const b=s.battle;for(const [id,level=1] of spells){
    const i=b.board.indexOf(null);b.board[i]={id,level};assert(g.battleQueue(b,i),id);
  }
  assert(g.battlePass(b));return spells.map(()=>g.battleUse(s));
}
function enemy(s){
  if(s.battle.phase==='player')assert(g.battlePass(s.battle));
  return g.battleMonsterTurn(s.battle);
}
assert.equal(g.BATTLE_SKILL.size,31);
// 실제 보상에서 배우고, 세 칸이 차면 교체한다. 고정된 추첨으로 두 장을 뽑아 합성한다.
for(const id of Object.keys(table)){
  const s=fight(['swing','rest','kick']),b=s.battle;
  b.phase='choice';b.offer=id;assert(g.battleChoose(b,true,'rest'));assert.deepEqual(b.skills,['swing',id,'kick']);
  assert(g.battleStart(s));const rng=Math.random;
  try{
    const rolls=[.9,0,.45,.9,0,.45];Math.random=()=>rolls.shift();
    assert(g.battleSummon(b));assert(g.battleSummon(b));
  }finally{Math.random=rng;}
  const indices=b.board.flatMap((m,i)=>m?.id===id?[i]:[]);
  assert.equal(indices.length,2);g.battleMove(b,...indices);assert(g.battleQueue(b,indices[1]));
  assert(g.battlePass(b));assert.equal(g.battleUse(s).level,2);
}
// F의 레어 보상 칸과 전투 경로를 확인한다. 효과를 쓰지 않으면 종전 F와 같은 결과다.
{
  const s=fight([],0),b=s.battle;
  for(const id of ['wound','drain','glare']){
    b.skills=[...g.BATTLE_SKILL.values()].filter(x=>x.id!==id&&['일반','희귀','레어'].includes(x.grade)).map(x=>x.id);
    assert.equal(g.battleOffer(b),id);
  }
  const plain=fight([],0),learned=fight(['drain'],0);
  for(let turn=0;turn<4;turn++){
    for(const f of [plain,learned])cast(f,[['shield',2],['sword',1]]);
    const a=enemy(plain),c=enemy(learned);
    for(const key of ['hit','blocked'])assert.equal(c[key],a[key]);
    for(const key of ['hp','mana','shield','turnSummons','phase'])assert.equal(learned.battle[key],plain.battle[key]);
    assert.equal(learned.battle.foe.hp,plain.battle.foe.hp);assert(!learned.battle.aid);
  }
}
for(const [id,values] of Object.entries(table)){
  const sk=g.BATTLE_SKILL.get(id);assert.deepEqual(sk.values,values);
  assert.equal(sk.grade,['wound','drain','glare'].includes(id)?'레어':'고급');
  for(const [i,power] of values.entries()){
    const s=fight([id]),b=s.battle,stats=stat(s);
    b.hp=1;b.effects.burn=7;b.effects.burnLeft=2;
    b.effects.ward=id==='dispirit'?100:0;b.effects.rage=id==='dispirit'?2:0;
    const [r]=cast(s,[[id,i+1]]);
    if(sk.type==='공격')assert.equal(r.amount,floor(stats.atk*power),id);
    if(sk.type==='회복'){assert.equal(r.amount,floor(stats.hp*power/100));assert.equal(b.effects.burnLeft,0);}
    if(sk.type==='버프'){assert.equal(b.effects.timed[id].value,power);assert.equal(b.effects.timed[id].left,3);}
    if(id==='dispirit'){assert.equal(b.effects.ward,0);assert.equal(b.effects.rage,0);}
    if(id==='wound')assert.equal(b.effects.timed.wound.value,Math.max(1,floor(stats.atk*[.5,1,1.6,2.4,3.6][i])));
  }
  const s=fight([id]),b=s.battle;
  for(let i=1;i<=5;i++){
    b.board[0]={id,level:i};b.board[1]={id,level:i};
    g.battleMove(b,0,1);assert.equal(b.board[1].level,Math.min(5,i+1));assert(g.battleValid(b));
  }
}
for(const id of ['wound','drain','glare']){
  const s=fight([id],0),b=s.battle;
  const before=b.foe.hp;cast(s,[[id]]);enemy(s);
  assert(b.effects.timed[id].left===2);
  const saved=JSON.parse(JSON.stringify(s));g.normalize(saved);
  assert.equal(saved.battle.site,b.site);assert.deepEqual(saved.battle.effects,b.effects);
  enemy(s);assert.equal(b.effects.timed[id].left,1);enemy(s);assert(!b.effects.timed[id]);
  assert.equal(b.foe.hp,before-(id==='wound'?floor(stat(s).atk*1.5)+3*floor(stat(s).atk*.5):0));
}
{
  const s=fight([],0),b=s.battle;
  assert(!b.effects);const hp=b.hp,attack=g.battleMonster(sites[0],5).attack;
  cast(s,[['shield']]);const shield=b.shield,action=enemy(s);
  assert.equal(action.hit,Math.max(0,attack-shield));assert.equal(b.hp,hp-action.hit);assert.equal(b.mana,35);
}
{
  const s=fight(['brace'],18,['wolf']),b=s.battle;
  b.aid.turn=1;b.aid.team.wolf.star=1;b.aid.enemy.first=true;b.shield=0;
  const incoming=g.staffRound(b,5,()=>.99,{contact:true,base:9,scaled:5.85});
  assert.equal(incoming,4,'직원 30% 약화는 중간 내림 없이 곱한다');
}
{
  const s=fight(['wound','focus','doping']),b=s.battle,atk=stat(s).atk;
  const [, ,r]=cast(s,[['focus',5],['doping',5],['wound',2]]);
  const immediate=(atk+40)*3;
  assert.equal(r.amount+r.echo,2*immediate);assert.equal(b.effects.timed.wound.value,atk+40);
  assert.equal(b.focus+b.doping,0);assert.equal(enemy(s).woundTick,atk+40);
  cast(s,[['wound',1]]);assert.equal(b.effects.timed.wound.left,3);assert.equal(b.effects.timed.wound.value,atk+40);
}
{
  const s=fight(['drain','glare','brace']),b=s.battle;
  const full=stat(s).hp,site=sites[18],old=site.stats[2];try{
    cast(s,[['drain',5],['glare',5],['brace',3]]);
    for(const [max,rate] of [[40*full,60],[40*full+1,30]]){
      site.stats[2]=max;assert.equal(g.keeperEffectValue(b,'glare'),rate);
      assert.equal(g.keeperEffectValue(b,'brace'),rate===60?50:25);
      b.effects.burn=11;b.effects.burnLeft=2;
      const act=g.monsterAction(b);assert.equal(act.damage,Math.max(1,floor((act.base+11)*(100-rate)/100)));
      assert.equal(b.effects.burn,11);
    }
    b.effects.will=25;b.effects.weak=20;b.effects.shadow=50;
    assert.equal(g.keeperStrike(b,100,0),174);
    enemy(s);cast(s,[['glare']]);assert.deepEqual(b.effects.timed.glare,{value:60,left:3});
  }finally{site.stats[2]=old;}
}
{
  for(const [crew,applied] of [[[],true],[['hero4'],false]]){
    const s=fight(['opening'],24,crew),b=s.battle;b.effects.turn=4;if(b.aid)b.aid.turn=6;
    enemy(s);assert.equal(b.effects.opened,applied);
    const spells=cast(s,[['opening'],['opening']]);for(const r of spells)assert.equal(r.amount,floor(stat(s).atk*3*(applied?1.5:1)));
    enemy(s);assert(!b.effects.opened);
  }
  const s=fight(['opening'],19);s.battle.effects.turn=4;enemy(s);assert(s.battle.effects.opened,'회복도 빈틈');
}
{
  for(const [site,turn,shouldHit] of [[19,4,false],[24,4,true],[18,0,true]]){
    const s=fight(['thorns'],site),b=s.battle;cast(s,[['thorns',2]]);
    b.effects.turn=turn;b.effects.burn=8;b.effects.burnLeft=2;b.shield=10000;b.focus=60;b.doping=40;b.effects.shadow=100;
    const act=enemy(s);assert.equal(act.thornsHit,shouldHit?floor(stat(s).atk*2.6):undefined);
    assert.equal(b.focus,60);assert.equal(b.doping,40);assert.equal(b.effects.timed.thorns.left,2);
  }
  const s=fight(['thorns'],24,['hero4']);cast(s,[['thorns']]);s.battle.effects.turn=4;s.battle.aid.turn=7;
  assert.equal(enemy(s).thornsHit,floor(stat(s).atk*1.3));
  const dead=fight(['thorns']);cast(dead,[['thorns']]);dead.battle.hp=1;
  assert.equal(enemy(dead).thornsHit,undefined);assert.equal(dead.battle.phase,'lost');assert(!dead.battle.effects);
}
{
  const s=fight(['soup','focus']),b=s.battle;b.hp=1;b.effects.burn=8;b.effects.burnLeft=2;
  const [,r]=cast(s,[['focus',5],['soup']]);assert.equal(b.hp,1+2*floor(stat(s).hp*.08));
  assert.equal(r.echo,r.amount);assert.equal(b.effects.burn,0);assert.equal(b.focus,0);
}
{
  const s=fight(['expose'],18,['novice']),b=s.battle;cast(s,[['expose',5]]);
  b.effects.ward=10;const hp=b.foe.hp;g.staffStrike(b,100,'목검');assert.equal(hp-b.foe.hp,115);
  b.effects.ward=50;const before=b.foe.hp;g.staffStrike(b,100,'아브라케다브라','fixed');assert.equal(before-b.foe.hp,100);assert.equal(b.effects.ward,50);
  const after=b.foe.hp;g.staffStrike(b,100,'임페리오','reflect');assert.equal(after-b.foe.hp,125);assert.equal(b.effects.ward,50);
  assert.equal(g.keeperStrike(b,100,0),75);
}
for(const id of ['wound','thorns'])for(const index of [18,38]){
  const s=fight([id,'expose'],index),b=s.battle;
  cast(s,[['expose'],[id]]);b.foe.hp=1;b.shield=10000;
  const gold=s.gold,act=enemy(s);assert(act.woundTick||act.thornsHit);
  if(index===38){assert(b.effects.frost);assert.deepEqual(b.effects.timed,{});assert.equal(s.gold,gold);}
  else{assert.equal(b.phase,'won');assert(!b.effects);assert(s.gold>gold);const taken=s.gold;assert(!g.battleMonsterTurn(b));assert.equal(s.gold,taken);}
}
{
  const s=fight(['drain','expose']);cast(s,[['drain'],['expose',2]]);
  const b=s.battle;g.restoreEncounter(s);assert.equal(b.effects.timed.expose.value,15);
  b.effects.timed={drain:{value:1e200,left:3},brace:{value:30,left:-1},bogus:{value:1,left:1}};
  g.restoreEncounter(s);assert.deepEqual(b.effects.timed,{});
  delete b.effects.timed;delete b.effects.opened;g.restoreEncounter(s);assert.deepEqual(b.effects.timed,{});assert.equal(b.effects.opened,false);
  g.battleLose(b,true);assert(!b.effects);
}
{
  // 공격 상승을 세 번 쓴 적도 기 꺾기 뒤에는 다시 한 번부터 센다.
  const s=fight(['dispirit','opening']),b=s.battle;
  b.foe.name='시비 거는 오크 싸움꾼';b.effects.turn=3;b.effects.rage=3;
  cast(s,[['dispirit']]);assert.equal(b.effects.rage,0);enemy(s);
  assert.equal(b.effects.rage,1);assert(b.effects.opened);
  b.foe.name='알 지키는 큰 도마뱀';b.effects.turn=4;enemy(s);
  assert(b.effects.ward>0&&b.effects.opened);
}
{
  // 그림자 분신·도핑!을 따로 소모하지 않는 추가 피해에도 약점 표시가 한 번만 붙는다.
  for(const [id,field,base] of [['wound','woundTick',.5],['thorns','thornsHit',1.3]]){
    const s=fight([id,'expose']),b=s.battle;
    cast(s,[[id],['expose',5]]);b.shield=1000;
    assert.equal(enemy(s)[field],floor(floor(stat(s).atk*base)*1.25));
  }
  const s=fight(['charge','expose']);const before=s.battle.foe.hp;
  cast(s,[['charge'],['expose',5]]);enemy(s);
  assert.equal(before-s.battle.foe.hp,floor(floor(stat(s).atk*4.5)*1.25));
}
console.log('주인 스킬 31개 · 공개판 31개 · 새 스킬 45단계 · 턴·경계·재시전·직원·저장·보상 검사 통과');
