// node tools/test-public-battle.js [공개판 v1.9.2의 index.html] · 정산 직전까지 진행한 전투는 결과만 주입한다.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
function load(file,previous=false){
  const html=fs.readFileSync(file,'utf8');
  const logic=html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
  function fn(name){
    const i=html.indexOf('function '+name+'(');
    assert(i>=0,name);
    return html.slice(i,html.indexOf('\n}',i)+2);
  }
  return new Function(logic+fn('validBackup')+fn('recordFrom')+`
    const GAME_VERSION=PUBLIC_VERSION;
    return {newState,validBackup,recordFrom,packBackup,battleStart,battleEarn,battleProceed,battleChoose,battleValid,
      BATTLE_SITES,staffOpen,version:PUBLIC_VERSION,
      set(s){state=s;return s;},
      observe(events){playObserver=(_id,event)=>events.push(event);},
      reload(s){return state=recordFrom(JSON.stringify(s))},
      ${previous?'':'STAFF,canDrawStaff,drawStaffBatch,staffEvolve,staffAssign,staffToggleCrew,crewLimit,'}
    };`)();
}
const game=load(path.join(__dirname,'../index.html'));
const old=process.argv[2]?load(process.argv[2],true):game;
if(old!==game)assert.equal(old.version,'1.9.2');
const f=game.BATTLE_SITES.slice(0,18),e=game.BATTLE_SITES.slice(18);
assert.equal(game.STAFF.length,22);
assert.equal(e.length,21);
const start=game.newState();
assert.equal(start.battle.site,f[0].id);
assert.deepEqual(start.battle.cleared,{});
assert(!start.battleGuideDone&&!game.staffOpen(start));
function fixture(){
  const s=old.set(old.newState());
  Object.assign(s,{inn:6,innkeeper:'솔잎',restaurantBuilt:true,restaurantLevel:1,hotSpringLevel:1,
    battleGuideDone:true,innTickets:20,playerId:'a'.repeat(32)});
  Object.assign(s.battle,{site:f.at(-1).id,stage:5,hp:20,mana:7,skills:['smash'],
    cleared:Object.fromEntries(f.map((site,i)=>[site.id,i===17?4:5]))});
  s.battle.board[3]={id:'smash',level:3};
  assert(old.battleStart(s));
  return s;
}
const last=fixture(),before=game.reload(last);
assert.equal(before.battle.phase,'player');
assert.equal(before.battle.site,f.at(-1).id);
assert(!game.staffOpen(before)&&!game.canDrawStaff(before));
for(const count of [1,10]){
  assert.equal(game.drawStaffBatch(before,count),null);
  assert.equal(before.innTickets,20);
  assert.deepEqual(before.staff,{});
}
before.inn=8;
assert(!game.staffOpen(before)&&!game.canDrawStaff(before));
old.set(last);
last.battle.foe.hp=0;
old.battleEarn(last);
for(const phase of ['won','choice']){
  if(phase==='choice')assert(old.battleProceed(last));
  const s=game.reload(last);
  assert.equal(s.battle.phase,phase);
  assert.equal(s.battle.offer,last.battle.offer);
  assert(!game.staffOpen(s));
  if(phase==='won')assert(game.battleProceed(s));
  assert(game.battleChoose(s.battle,true));
  assert.equal(s.battle.site,e[0].id);
  assert(game.staffOpen(s));
  assert(s.battle.skills.includes(last.battle.offer));
  assert.equal(s.gold,last.gold);
  assert.equal(s.innTickets,last.innTickets);
  assert(!game.battleProceed(s));
}
assert(old.battleChoose(last.battle,false));
if(old!==game)assert.equal(last.battle.phase,'done');
Object.assign(last.battle,{phase:'done',site:f.at(-1).id,stage:5,mana:17,pendingChests:['armorChest']});
for(const k of ['staff','staffAuto','staffAlerts','autoStations','dragonIntroSeen','crewSpotSeen'])delete last[k];
let s=game.reload(last);
assert(game.staffOpen(s)&&game.canDrawStaff(s));
assert.equal(s.battle.site,e[0].id);
assert.equal(s.battle.stage,1);
assert.equal(s.battle.phase,'ready');
for(const key of ['mana','board','skills','pendingChests'])assert.deepEqual(s.battle[key],last.battle[key],key);
assert.deepEqual(s.staff,{});
s.staffLegend=true;
const batch=game.drawStaffBatch(s,10,()=>0);
assert.equal(s.innTickets,last.innTickets-10);
assert(batch.every(d=>d.item.id==='knight'));
assert.equal(s.staff.knight.pieces,90);
assert.equal(s.inn,6);
s.inn=7;s.farmLevel=1;
assert(game.staffEvolve(s,'knight'));
assert(game.staffAssign(s,'knight',batch[0].item.places[0]));
assert(game.staffToggleCrew(s,'knight'));
assert.equal(s.staff.knight.pieces,70);
assert.equal(s.staff.knight.star,2);
const wire=JSON.parse(decodeURIComponent(escape(atob(game.packBackup(s,'public'))))).save;
assert(game.validBackup(wire));
if(old!==game)assert(!old.validBackup(wire),'구판의 연동·백업 검사에서 새 E 전투를 거절해야 한다');
const restored=game.reload(wire);
assert.deepEqual(restored.staff,s.staff);
assert.deepEqual(restored.battle.crew,['knight']);
assert.equal(restored.staffLegend,undefined);
// 예전 저장에서 근무와 동행은 모두 유지하고 레벨 제한을 넘긴 경험치만 정리한다.
const previous=structuredClone(wire);
previous.keeper.lv=20;
Object.assign(previous.staff.knight,{xp:1100,work:3599999,workHour:true});
const capped=game.reload(previous);
assert.equal(capped.staff.knight.xp,950);
assert.equal(capped.staff.knight.work,0);
assert.equal(capped.staff.knight.place,restored.staff.knight.place);
assert.deepEqual(capped.battle.crew,['knight']);
s=game.set(restored);
const events=[];
game.observe(events);
let total=0;
for(const [i,site] of e.entries()){
  assert.equal(s.battle.site,site.id);
  assert.equal(game.crewLimit(s.battle),i<14?1:2);
  for(let stage=1;stage<=5;stage++){
    assert.equal(s.battle.stage,stage);
    assert(game.battleStart(s));
    assert(game.validBackup(s),site.id+' 시작');
    assert(s.battle.aid.team.knight);
    s.battle.foe.hp=0;
    game.battleEarn(s);
    if(site.dragon&&stage===5){
      assert(s.battle.effects.frost);
      s=game.reload(s);
      assert(s.battle.effects.frost);
      s.battle.foe.hp=0;
      game.battleEarn(s);
    }
    assert.equal(s.battle.phase,'won');
    assert(game.validBackup(s),site.id+' 보상');
    const gold=s.gold,mana=s.battle.mana;
    s=game.reload(s);
    assert.equal(s.gold,gold);
    assert.equal(s.battle.mana,mana);
    assert(game.battleProceed(s));
    if(stage===5)assert(game.battleChoose(s.battle,false));
    total++;
  }
}
assert.equal(total,105);
const stages=e.flatMap(site=>[1,2,3,4,5].map(stage=>[site.id,stage]));
for(const reason of ['start','win']){
  assert.deepEqual(events.filter(ev=>ev.kind==='battle'&&ev.reason===reason).map(ev=>[ev.site,ev.stage]),stages);
}
s=game.reload(s);
assert.equal(s.battle.phase,'done');
assert.equal(s.battle.site,e.at(-1).id);
assert(game.staffOpen(s)&&!game.battleStart(s));
console.log('공개판 전투 OK · F 진행/결과/선택/완료 이관 · 직원 획득/진화/배치/동행/백업 · E 105스테이지 정산과 최종보스 종료');
