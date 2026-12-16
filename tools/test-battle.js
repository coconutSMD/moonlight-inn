// node tools/test-battle.js — 게임이 실제로 쓰는 LOGIC 구역과 저장 변환을 검사한다.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../dev/index.html'),'utf8');
const logic=html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
let seed=42;
const math=Object.create(Math);
math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
const sim=new Function('Math',logic+`
  const GAME_VERSION=DEV_VERSION;
  return {newState,parseSave,keeperStats,keeperFrom,keeperBonuses,BATTLE_SITES,BATTLE_SKILLS,battleMonster,battleStart,
    battleSummon,battleMove,battleUse,battlePass,battleMonsterTurn,battleLose,battleProceed,battleChoose,battleOffer,
    battleValid,battlePrize,battleRecharge,battleRecover,restoreBattle};
`)(math);
const {BATTLE_SITES:sites,BATTLE_SKILLS:skills}=sim;
const tile=(id='sword',level=1)=>({id,level});
const reload=s=>sim.parseSave(JSON.stringify(s));
function fresh(){
  const s=sim.newState();
  s.inn=6;s.welcomeLevels=[2,3,5]; // 불러올 때 이미 수령한 웰컴 보상을 전투 보상으로 세지 않는다.
  s.keeper=sim.keeperFrom({lv:15,hpUps:'12121212121212',hp:1});
  assert(sim.battleStart(s));
  assert.equal(s.battle.hp,sim.keeperStats(s.keeper).hp);
  return s;
}
function use(s,id,level=1){s.battle.board[0]=tile(id,level);return sim.battleUse(s,0);}
{
  const old=sim.newState();
  delete old.battle;
  const s=reload(old),b=s.battle;
  assert.equal(b.mana,20);
  s.inn=5;assert(!sim.battleStart(s));
  s.inn=6;assert(sim.battleStart(s));
  assert(!sim.battleStart(s));
  const start=Date.now();
  assert(sim.battleSummon(b,start));assert.equal(b.mana,19);
  assert.equal(b.board.filter(Boolean).length,1);
  assert.deepEqual(reload(s).battle,b);
  sim.battleRecover(b,start+299999);assert.equal(b.mana,19);
  sim.battleRecover(b,start+300000);assert.equal(b.mana,20);
  for(let n=0;n<20;n++)assert(sim.battleSummon(b,start+300001));
  assert(!sim.battleSummon(b));
  assert.equal(sim.restoreBattle(structuredClone(b),start+1200001).mana,3);
  s.innTickets=0;assert(!sim.battleRecharge(s));assert.equal(b.mana,0);
  s.innTickets=1;assert(sim.battleRecharge(s));assert.equal(s.innTickets,0);assert.equal(b.mana,20);
  s.innTickets=2;
  assert(!sim.battleRecharge(s));assert.equal(s.innTickets,2);
  assert(sim.battlePass(b));assert.equal(reload(s).battle.phase,'enemy');
  sim.battleMonsterTurn(b);
  assert.equal(b.mana,22);assert(!sim.battleRecharge(s));assert.equal(s.innTickets,2);
  sim.battleRecover(b,start+36000000);assert.equal(b.mana,22);
  assert.equal(sim.battleMonsterTurn(b),false);
  b.board.fill(tile());assert(!sim.battleSummon(b));assert.equal(b.mana,22);
  assert(sim.battleMove(b,0,1));assert.deepEqual(b.board[1],tile('sword',2));
  assert(!sim.battleMove(b,2,1));assert(sim.battleMove(b,2,0));
  assert(sim.battleMove(b,0,'trash'));assert.equal(b.mana,22);
  for(const [id,level] of [['sword',7],['helm',7],['punch',5]]){
    b.board[0]=tile(id,level);b.board[1]=tile(id,level);
    assert(!sim.battleMove(b,0,1));assert(!sim.battleMove(b,0,-1));
    b.board[1]=tile('axe',level);assert(!sim.battleMove(b,0,1));
    assert.deepEqual(b.board[0],tile(id,level));
  }
  b.board.fill(null);
  for(const corrupt of [{board:[]},{cleared:1},{stage:6},{skills:['abc']},{offer:'abc'},{mana:-1},{foe:null}]){
    assert(!sim.battleValid({...b,...corrupt}));
  }
}
{
  const s=fresh(),b=s.battle,start=Date.now();
  b.mana=10;b.regenAt=start;s.innTickets=2;
  assert.equal(reload(s).battle.mana,10);
  b.mana=19;
  assert(sim.battleRecharge(s,start));assert.equal(b.mana,20);assert.equal(s.innTickets,1);
  assert(sim.battleSummon(b,start));assert.equal(b.mana,19);
  assert(!sim.battleRecharge(s,start+300000));assert.equal(b.mana,20);assert.equal(s.innTickets,1);
}
// 전투는 여관 운영 8시간 제한과 별개다. 장기 미접속으로 마력 외에는 진행되지 않는다.
{
  const s=fresh(),b=s.battle;
  Object.assign(b,{site:sites[2].id,stage:3,cleared:{[sites[2].id]:2},hp:26,
    foe:{name:'말랑 슬라임',hp:300},skills:['punch','focus'],mana:3,regenAt:Date.now()-365*86400000});
  b.board[31]=tile('punch',3);b.board[56]=tile('axe',2);
  use(s,'shield',3);use(s,'focus',2);
  const restored=reload(s);
  assert.deepEqual(restored.battle,{...b,mana:20,regenAt:restored.battle.regenAt});
  const result=sim.battleUse(restored,56);
  assert.deepEqual([result.amount,result.echo,restored.battle.phase],[35,24,'enemy']);
  const next=reload(restored);
  assert.equal(sim.battleMonsterTurn(next.battle).hit,0);
  next.battle.regenAt=Date.now()-30*86400000;
  assert.equal(reload(next).battle.mana,22);
}
{
  const s=fresh(),b=s.battle,hp=b.hp;
  assert.equal(use(s,'axe',2).amount,35);
  use(s,'shield',3);use(s,'armor',2);
  assert.equal(b.phase,'enemy');assert.equal(b.shield,9);
  assert(!sim.battleUse(s,0));assert(!sim.battleSummon(b));assert(!sim.battlePass(b));
  const action=sim.battleMonsterTurn(b);
  assert.equal(action.blocked,3);assert.equal(action.hit,0);assert.equal(b.hp,hp);
  assert.equal(b.shield,0);assert.equal(b.used,0);assert.equal(b.mana,22);
  use(s,'helm',1);sim.battlePass(b);sim.battleMonsterTurn(b);
  assert.equal(b.hp,hp-2);
  b.hp=1;sim.battlePass(b);sim.battleMonsterTurn(b);
  assert.equal(b.phase,'lost');assert.equal(b.stage,1);assert.equal(b.board.filter(Boolean).length,0);
}
{
  const s=fresh(),b=s.battle;
  b.skills=['doping','focus','triple'];
  use(s,'doping',5);use(s,'doping');assert.equal(b.doping,40);
  use(s,'focus');sim.battleMonsterTurn(b);
  assert.deepEqual(reload(s).battle,b);
  const hit=use(s,'triple');
  assert.deepEqual([hit.hits,hit.amount,hit.echo],[3,117,69]);
  assert.equal(b.focus+b.doping,0);
  use(s,'focus',5);use(s,'shield',3);assert.equal(b.shield,12);
  b.skills=['lunch'];sim.battleMonsterTurn(b);use(s,'lunch',5);
  assert.equal(b.hp,sim.keeperStats(s.keeper).hp);
}
{
  assert.equal(skills.length,15);
  for(const skill of skills)for(let level=1;level<=5;level++){
    const s=fresh();s.battle.skills=[skill.id];
    assert.equal(use(s,skill.id,level).type,skill.type);
    assert(sim.battleValid(s.battle));
  }
  const s=fresh(),b=s.battle;
  b.skills=['rest','punch','triple'];
  const tally={일반:0,희귀:0,레어:0};
  for(let i=0;i<10000;i++){
    const offer=sim.battleOffer(b);
    assert(!b.skills.includes(offer));
    tally[skills.find(k=>k.id===offer).grade]++;
  }
  for(const [i,total] of Object.values(tally).entries())assert(Math.abs(total-[5400,3000,1600][i])<180);
  b.offer='focus';b.phase='choice';b.board[3]=tile('punch',4);
  assert(!sim.battleChoose(b,true,'not-held'));
  assert(sim.battleChoose(b,true,'punch'));assert.equal(b.board[3],null);
  for(const owned of [[],['rest','focus']]){
    b.phase='player';b.skills=owned;const tally=[0,0,0];b.board.fill(null);
    for(let i=0;i<10000;i++){
      b.mana=20;assert(sim.battleSummon(b));
      const m=b.board.find(Boolean);assert.equal(m.level,1);
      tally[['sword','axe','bow'].includes(m.id)?0:owned.includes(m.id)?2:1]++;
      b.board.fill(null);
    }
    const expected=owned.length?[4000,3000,3000]:[5500,4500,0];
    for(let i=0;i<3;i++)assert(Math.abs(tally[i]-expected[i])<180);
  }
}
{
  const s=fresh(),b=s.battle,hp=b.hp;
  b.hp=10;b.board[1]=tile('bow',3);
  use(s,'sword',7);
  assert.equal(b.hp,10+Math.floor(hp/5));
  assert.equal(b.phase,'won');assert.equal(b.used,0);
  assert.deepEqual(reload(s).battle,b);
  const before=[s.gold,s.keeper.exp,JSON.stringify(s.guestWorld.items)];
  assert(sim.battleProceed(s));assert.equal(b.mana,22);assert.deepEqual(b.board[1],tile('bow',3));
  assert(!sim.battleProceed(s));assert(sim.battleLose(b));
  b.phase='ready';sim.battleStart(s);
  use(s,'sword',7);
  assert.deepEqual([s.gold,s.keeper.exp,JSON.stringify(s.guestWorld.items)],before);
  assert.equal(b.reward.gold,0);
  const x=fresh();sim.keeperBonuses.set(x.keeper,{hp:0,atk:0,luck:99});
  const rng=math.random;
  for(const roll of [.499,.5]){
    math.random=()=>roll;
    x.battle.cleared={};x.battle.phase='player';x.battle.foe.hp=1;
    use(x,'sword');assert.equal(x.battle.reward.items.length,roll<.5?2:1);
  }
  math.random=rng;
}
{
  assert.equal(sites.length,18);
  assert.equal(sites[3].id,'see-off-adventurers');assert.equal(sites[3].elite,'너구리 막내');
  assert.equal(sites[14].elite,'너구리 삼형제');
  assert.equal(sites[17].id,'drive-wolves-from-gate');
  let s=fresh();
  for(const [n,site] of sites.entries()){
    const sum={gold:0,items:0,exp:0};
    if(n)assert(sim.battleStart(s));
    for(let stage=1;stage<=5;stage++){
      const b=s.battle,monster=sim.battleMonster(site,stage),mana=b.mana;
      assert.equal(b.site,site.id);assert.equal(b.stage,stage);
      assert.equal(b.foe.hp,(280+n*20)*(stage===5?2.5:stage===4?1.5:1));
      assert.equal(monster.attack,Math.floor((3+Math.floor(n/4))*(stage===5?2:stage===4?1.5:1)));
      assert.equal(monster.slots,n<2||stage<4?0:n>=10&&stage===5?2:1);
      b.board[5]=tile('axe');use(s,'sword',7);assert.equal(b.phase,'won');
      assert(sim.battleValid(b));assert.equal(b.cleared[b.site],stage);
      if(!site.items.length)assert.equal(b.reward.items.length,0);
      sum.gold+=b.reward.gold;sum.items+=b.reward.items.length;sum.exp+=b.reward.exp;
      if(stage===5)assert(!b.board.some(Boolean));
      assert(sim.battleProceed(s));
      if(stage===5){
        assert.equal(b.phase,'choice');const saved=reload(s);
        assert.deepEqual(saved.battle,b);s=saved;
        assert(sim.battleChoose(s.battle,n!==3,s.battle.skills[0]));
        assert(!sim.battleChoose(s.battle,true));
      }
      if(n<17||stage<5)assert.equal(s.battle.mana,mana+2);
    }
    if(n===0)assert.deepEqual(sum,{gold:195,items:8,exp:420});
  }
  assert.equal(s.battle.phase,'done');assert.equal(s.battle.skills.length,3);
  assert.equal(s.innTickets,0);assert.equal(s.costume.tickets,0);
  assert.deepEqual(reload(s).battle,s.battle);
}
console.log('전투 OK · F 18곳 90스테이지 · 스킬 15종 · 소환/합성/턴 · 중단/복구 · 최초 보상/증강');
