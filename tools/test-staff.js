// 개발판 직원 22명: 실제 저장, 추첨, 배치, 운영 시간, 45곳 진행, 턴 효과. node tools/test-staff.js
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../dev/index.html'),'utf8');
const logic=html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const g=new Function(logic+`
  const GAME_VERSION=DEV_VERSION;
  return {newState,parseSave,keeperFrom,gainKeeperExp,keeperNeed,staffOpen,staffName,staffLifeInfo,staffOwnerHit,STAFF,STAFF_ICONS,STAFF_FIGURES,staffFace,STAFF_GRADES,STAFF_TICKETS,STAFF_REPEAT_PIECES,
    BATTLE_SITES,canDrawStaff,staffPools,drawStaff,drawStaffBatch,staffStars,staffFrom,staffReady,newestTop,staffStats,staffGain,staffEvolve,
    staffAssign,staffAt,staffCapacity,staffShiftRoster,staffJobs,staffWork,staffToggleCrew,crewLimit,staffRound,staffStart,staffPrice,
    FARM_SEEDS,RECIPE_CATALOG,plantFarm,harvestFarm,takePreparedDish,storePreparedDish,cookSlot,startCooking,
    battlePrize,summonLimit,battleMonster,battlePrepare,battleStart,battlePass,battleMonsterTurn,battleEarn,battleProceed,battleChoose,
    battleUse,battleLose,battleSummon,battleMove,battleSort,battleQueue,battleOpenChest,E_MOVES,nextMove,staffTier,staffServiceChance,SAUNA,HOT_SPRING,staffBath,nextEnhanceChance,
    set:s=>state=s,advance,kstDay,beginService,finishService,GUESTS,kitchenDuration};`)();
const hour=3600000,now=Date.UTC(2026,11,26,3),sites=g.BATTLE_SITES;
function withRoll(roll,fn){
  const original=Math.random;
  try{Math.random=()=>roll;return fn();}finally{Math.random=original;}
}
function fresh(lv=30){
  const s=g.newState();
  Object.assign(s,{inn:8,innTickets:3,keeper:g.keeperFrom({lv}),welcomeLevels:[2,3,5],nextGuest:1e12,
    dodoringLetter:'read',openingCue:'',yardGuide:'read',farmLevel:1,restaurantBuilt:true,restaurantLevel:1,
    hotSpringLevel:3,saunaLevel:2,battleGuideDone:true});
  Object.assign(s.guestWorld,{itemGuide:'read',merchantGuide:'read',bagUnlocked:true});
  s.battle.cleared=Object.fromEntries(sites.slice(0,18).map(r=>[r.id,5]));
  g.set(s);return s;
}
function own(s,id,star=1,xp=0){Object.assign(s.staff,g.staffFrom({[id]:{star,xp}}));return s.staff[id];}
function reload(s){const restored=g.parseSave(JSON.stringify(s));assert(restored);g.set(restored);return restored;}
function enter(s,i,stage=1){
  const b=s.battle;
  Object.assign(b,{site:sites[i].id,stage,phase:'ready',foe:null,hp:100,cleared:Object.fromEntries(sites.slice(0,i).map(r=>[r.id,5]))});
  return b;
}
assert.equal(g.STAFF.length,22);
// 이름으로 연결하므로 원화가 빠지거나 서로 다른 스킬이 같은 그림을 가리키면 배포 전에 잡는다.
const names=g.STAFF.flatMap(d=>[...d.life,...d.skills].map(([name])=>name));
assert.deepEqual(Object.keys(g.STAFF_ICONS).sort(),names.sort());
assert.equal(new Set(Object.values(g.STAFF_ICONS)).size,names.length);
// 22명 모두 근무지별로 해당 스킬만 노출한다. 직원 정보창과 원본 아이콘·해금 조건을 공유한다.
for(const def of g.STAFF)for(const place of def.places)for(const star of [1,2,3]){
  const skills=def.life.map((_,i)=>g.staffLifeInfo(def,i,star,place));
  assert.ok(skills.some(Boolean),def.id+' '+place);
  skills.forEach((skill,i)=>{
    if(!skill)return;
    const profile=g.staffLifeInfo(def,i,star);
    assert.ok(skill.name&&skill.text&&profile.text.includes(skill.text));
    assert.equal(skill.icon,g.STAFF_ICONS[def.life[i][0]]);
    assert.equal(skill.ready,i===0||star>=2);
  });
}
{
  const s=fresh(),ids=place=>g.staffShiftRoster(s,place).list.map(row=>row.def.id);
  assert.deepEqual(ids('온천'),[]);
  own(s,'hero1');
  assert.deepEqual(ids('온천'),[]);
  assert.deepEqual(ids('식당'),['hero1']);
  // 예전 저장에서 잠긴 시설에 근무하고 있으면 해제 후에만 명단에서 빠진다.
  s.staff.hero1.place='온천';
  assert.deepEqual(ids('온천'),['hero1']);
  assert(g.staffAssign(s,'hero1',''));
  assert.deepEqual(ids('온천'),[]);
  for(const def of g.STAFF)own(s,def.id);
  const locked={온천:['hero1'],식당:[],농장:['hero3'],찜질방:['hero2','hero4']};
  for(const star of [1,2,3]){
    for(const me of Object.values(s.staff))me.star=star;
    for(const [place,second] of Object.entries(locked)){
      const eligible=g.STAFF.filter(d=>d.places.includes(place)&&(star>1||!second.includes(d.id)));
      assert.deepEqual(ids(place).sort(),eligible.map(d=>d.id).sort());
    }
  }
  s.hotSpringLevel=6;
  assert.equal(g.staffCapacity(s,'온천'),2);
  assert(g.staffAssign(s,'h001','온천'));
  const rows=g.staffShiftRoster(s,'온천').list;
  assert(rows.some(row=>row.here&&row.def.id==='h001'));
  assert(rows[0].def.tier>rows.find(row=>row.here).def.tier);
  assert(rows.every((row,i)=>!i||rows[i-1].def.tier>=row.def.tier));
  assert(g.staffAssign(s,'wolf','온천'));
  assert.deepEqual(ids('온천'),['wolf','h001']);
  assert(ids('찜질방').includes('wolf'));
  assert(g.staffAssign(s,'wolf','찜질방'));
  assert.deepEqual(ids('찜질방'),['wolf']);
  assert.equal(ids('온천').length,7);
}
const workPoses={농장:'farm',식당:'restaurant',온천:'onsen',찜질방:'sauna'};
const illustrated=['knight','wizard','h001','novice','ghost','punk','fan','granny','hunter','wolf','chemist','pirate','bear','trainer','hacker','idol','hero1','hero2','hero3','hero4','bloom','dusk'];
assert.equal(g.STAFF.find(d=>d.id==='hero1').name,'론 위즐리');
assert.equal(g.STAFF.find(d=>d.id==='hero2').name,'용감한 쿠키');
assert.equal(g.STAFF.find(d=>d.id==='hero3').name,'맹구');
assert.equal(g.STAFF.find(d=>d.id==='hero4').name,'굼바');
const bloom=g.STAFF.find(d=>d.id==='bloom');
assert.deepEqual([1,2,3].map(star=>g.staffName(bloom,star)),['이상해씨','이상해풀','이상해꽃']);
assert.equal(g.STAFF.find(d=>d.id==='dusk').name,'볼드모트');
assert.deepEqual(Object.keys(g.STAFF_FIGURES).sort(),[...illustrated].sort());
for(const id of illustrated){
  const art=g.STAFF_FIGURES[id],def=g.STAFF.find(d=>d.id===id);
  const pool=g.staffPools()[def.tier];
  const gradeRoll=g.STAFF_GRADES.slice(0,def.tier).reduce((sum,[_,rate])=>sum+rate,0)/10000;
  const itemRoll=(pool.items.indexOf(def)+.5)/pool.items.length;
  for(const star of [1,2,3]){
    assert.equal(g.staffFace(def,star),art[star].portrait);
    for(const pose of ['idle','portrait',...def.places.map(place=>workPoses[place])]){
      assert.equal(art[star][pose]?.split('?')[0],'img/staff-info/'+id+'_'+pose+'_'+star+'star.webp');
    }
    const s=fresh();own(s,id,star).pieces=20;
    const rolls=[gradeRoll,itemRoll];
    const result=g.drawStaff(s,()=>rolls.shift());
    assert.equal(result.item.id,id);
    assert.equal(result.item.art,art[1].stand);
    assert.equal(result.item.art.split('?')[0],'img/staff-info/'+id+'_stand_1star.webp');
    assert.equal(result.total,30);assert.equal(result.star,star);assert.equal(s.staff[id].star,star);
  }
}
for(const url of [...Object.values(g.STAFF_ICONS),...Object.values(g.STAFF_FIGURES).flatMap(art=>art.slice(1).flatMap(Object.values))]){
  assert.match(url,/\?h=[0-9a-f]{8}$/);
  assert(fs.existsSync(path.join(__dirname,'../dev',url.split('?')[0])),url);
}
assert.equal(new Set(g.STAFF.map(r=>r.id)).size,22);
assert.deepEqual(g.staffPools().map(p=>p.items.length),[8,8,4,1,1]);
assert.equal(g.STAFF_TICKETS,1);assert.equal(g.STAFF_REPEAT_PIECES,10);
assert(g.staffReady());assert(!g.staffReady([]));assert.equal(g.newestTop(g.staffPools()).id,'dusk');
for(const r of g.STAFF)assert(fs.existsSync(path.join(__dirname,'../dev',r.art.split('?')[0])));
{
  const start=g.newState();
  assert(g.staffOpen(start));
  assert(start.battleGuideDone);
  assert.equal(start.battle.site,sites[18].id);
  assert.equal(g.crewLimit(start.battle),1);
  assert.deepEqual(start.battle.cleared,Object.fromEntries(sites.slice(0,18).map(site=>[site.id,5])));
  assert(!g.canDrawStaff(start));
  for(const trial of [undefined,true,false]){
    const old=fresh();enter(old,0);old.staffTrial=trial;
    own(old,'knight',2).pieces=14;
    const s=reload(old);
    assert(!Object.hasOwn(s,'staffTrial'));assert(g.staffOpen(s)&&g.canDrawStaff(s));
    assert.deepEqual([s.innTickets,s.staff.knight.star,s.staff.knight.pieces],[3,2,14]);
    assert(!g.canDrawStaff(s,g.STAFF,10));assert(!g.canDrawStaff(s,[]));
    s.innTickets=0;assert(!g.canDrawStaff(s));
  }
}
{
  const s=fresh();s.inn=6;s.innTickets=10000;enter(s,0);
  const counts=[0,0,0,0,0];
  for(let n=0;n<10000;n++){
    let roll=(n+.5)/10000;
    const {item,pieces}=g.drawStaff(s,()=>{const v=roll;roll=0;return v;});
    assert.equal(pieces,counts[item.tier]++?10:0);
  }
  assert.deepEqual(counts,[7000,2050,700,150,100]);assert.equal(s.innTickets,0);
  s.staff['dummy-b']={pieces:40};
  const back=reload(reload(s));assert.equal(back.retiredStaff['dummy-b'].pieces,40);
  assert(!back.staff['dummy-b']);assert.equal(back.innTickets,0);assert.equal(back.staff.dusk.pieces,99*g.STAFF_REPEAT_PIECES);
}
{
  const s=fresh();s.innTickets=9;
  const noRoll=()=>assert.fail('뽑을 수 없으면 추첨도 하지 않는다');
  assert(!g.canDrawStaff(s,g.STAFF,10));assert.equal(g.drawStaffBatch(s,10,noRoll),null);
  assert.equal(s.innTickets,9);assert.deepEqual(s.staff,{});
  s.innTickets=10;
  for(const n of [undefined,0,2,11])assert.equal(g.drawStaffBatch(s,n,noRoll),null);
  assert.equal(g.drawStaffBatch(s,10,noRoll,[]),null);
  // 열 칸이 전부 같은 직원이어도 처음 한 번만 신규이고, 각 칸에는 그때의 조각 수가 남는다.
  const ten=g.drawStaffBatch(s,10,()=>0);
  assert.deepEqual(ten.map(d=>d.pieces),[0,10,10,10,10,10,10,10,10,10]);
  assert.deepEqual(ten.map(d=>d.total),[0,10,20,30,40,50,60,70,80,90]);
  assert(ten.every(d=>d.item.id==='knight'&&d.star===1));
  const back=reload(s);assert.equal(back.innTickets,0);assert.equal(back.staff.knight.pieces,90);
}
{
  // 개발판의 ‘레전드 확정 뽑기’. 1회는 늘 레전드, 10회는 한 명 이상이고 이미 레전드가 나왔으면 그대로 둔다. 티켓과 조각은 평소와 같다.
  const s=fresh();s.innTickets=31;s.staffLegend=true;
  assert(reload(s).staffLegend);
  assert.equal(g.drawStaff(s,()=>0).item.id,'dusk');assert.equal(s.innTickets,30);
  const ten=g.drawStaffBatch(s,10,()=>0);
  assert.deepEqual(ten.map(d=>d.item.id),['dusk',...Array(9).fill('knight')]);assert.equal(ten[0].pieces,10);
  const lucky=[.99999,0,...Array(18).fill(0)];
  assert.equal(g.drawStaffBatch(s,10,()=>lucky.shift()).filter(d=>d.item.id==='dusk').length,1);assert.equal(lucky.length,0);
  assert.equal(s.innTickets,10);
  for(let n=0;n<10;n++)assert.equal(g.drawStaff(s).item.id,'dusk');
  s.innTickets=1;delete s.staffLegend;assert.equal(g.drawStaff(s,()=>0).item.id,'knight');assert(!reload(s).staffLegend);
}
{
  // 10회 연출에는 레전드가 뽑힌 순서대로 모두 나오고, 없으면 가장 높은 등급 한 명(처음 만난 직원 먼저)만 나온다.
  const card=(tier,name,pieces=0)=>({item:{tier,name},pieces}),stars=(...draws)=>g.staffStars(draws).map(d=>d.item.name);
  assert.deepEqual(stars(card(0,'가'),card(4,'나'),card(3,'다'),card(4,'라'),card(4,'나',10)),['나','라','나']);
  assert.deepEqual(stars(card(0,'가'),card(3,'나',10),card(1,'다'),card(3,'라'),card(3,'마')),['라']);
  assert.deepEqual(stars(card(0,'가',10),card(2,'나',10),card(2,'다',10)),['나']);
  assert.deepEqual(stars(card(4,'가',10)),['가']);
}
{
  // 같은 난수라면 열 번 따로 뽑은 결과와 수량, 순서, 저장 상태가 같다.
  function run(batch){
    const s=fresh();s.innTickets=11;own(s,'knight',3).pieces=20;
    const rolls=[0,.01,.81,.1,0,.19,.94,.3,0,.01,.98,.38,0,.55,.82,.53,.01,.19,.9998,.1];
    const rand=()=>rolls.shift();
    const draws=batch?g.drawStaffBatch(s,10,rand):Array.from({length:10},()=>g.drawStaff(s,rand));
    assert.equal(draws[0].star,3);assert.equal(draws[0].total,30);assert.equal(draws[4].total,40);
    assert.equal(rolls.length,0);assert.equal(s.innTickets,1);
    return {draws,staff:reload(s).staff};
  }
  assert.deepEqual(run(true),run(false));
}
{
  const s=fresh(),me=own(s,'bloom');me.pieces=19;assert(!g.staffEvolve(s,'bloom'));
  me.pieces=130;
  const stats=()=>g.staffStats(s,'bloom');
  assert.equal(stats().atk,101);assert(g.staffEvolve(s,'bloom'));assert.equal(stats().atk,151.5);
  assert(g.staffEvolve(s,'bloom'));assert.equal(stats().atk,202);assert.equal(me.pieces,10);assert(!g.staffEvolve(s,'bloom'));
  g.staffGain(s,'bloom',25000);assert.equal(stats().lv,30);assert.equal(stats().progress,0);
  s.keeper=g.keeperFrom({lv:110});assert.equal(stats().lv,30);
  g.staffGain(s,'bloom',5);assert.equal(stats().progress,5);
  assert(!g.staffAssign(s,'bloom','온천'));assert(g.staffAssign(s,'bloom','농장'));
  own(s,'dusk');assert(!g.staffAssign(s,'dusk','농장'));
  assert(g.staffAssign(s,'bloom','식당'));assert(g.staffAssign(s,'dusk','농장'));
  assert.equal(g.staffPrice(s,{price:1000}),1100);assert.equal(reload(s).staff.bloom.place,'식당');
  assert.equal(g.staffCapacity(s,'농장'),1);
}
// 근무지는 한 곳이다. 이동과 해제, 재접속을 거쳐도 별도로 편성한 동료는 그대로다.
{
  let s=fresh();enter(s,18);own(s,'bloom',2);own(s,'dusk');
  const places=()=>['식당','농장','온천','찜질방'].filter(f=>g.staffAt(s,f).includes('bloom'));
  assert(g.staffAssign(s,'bloom','농장'));assert(g.staffToggleCrew(s,'bloom'));
  assert.deepEqual(places(),['농장']);
  assert(g.staffAssign(s,'bloom','식당'));assert.deepEqual(places(),['식당']);
  assert(g.staffAssign(s,'dusk','농장'));assert(!g.staffAssign(s,'bloom','농장'));
  s=reload(s);assert.deepEqual(places(),['식당']);assert.deepEqual(s.battle.crew,['bloom']);
  assert(g.staffAssign(s,'bloom',''));assert.deepEqual(places(),[]);assert.deepEqual(s.battle.crew,['bloom']);
}
// 주인 레벨에 도달한 직원은 근무 시간과 경험치를 미리 쌓지 않는다.
{
  let s=fresh(20);
  const id='dusk',me=own(s,id,2,948);
  assert(g.staffAssign(s,id,'농장'));
  g.staffWork(s,hour+5000);
  assert.equal(me.xp,950);assert.equal(me.work,0);
  g.staffWork(s,24*hour+hour/2);g.staffGain(s,id,400);
  assert.equal(me.xp,950);assert.equal(me.work,0);
  assert.equal(g.staffStats(s,id).progress,0);
  // 종전 저장에 남은 초과분은 정리하고 성급, 근무지, 다른 직원의 정상 진행은 보존한다.
  me.xp=1100;me.work=hour-1;
  own(s,'knight',1,949).work=1500;
  s=reload(s);
  assert.equal(s.staff[id].xp,950);assert.equal(s.staff[id].work,0);
  assert.equal(s.staff[id].place,'농장');assert.equal(s.staff[id].star,2);
  assert.equal(s.staff.knight.xp,949);assert.equal(s.staff.knight.work,1500);
  g.gainKeeperExp(s,g.keeperNeed(20));
  assert.equal(g.staffStats(s,id).lv,20);assert.equal(g.staffStats(s,id).progress,0);
  g.staffWork(s,hour-1);assert.equal(s.staff[id].xp,950);
  s=reload(s);g.staffWork(s,1);assert.equal(g.staffStats(s,id).progress,7);
  g.staffGain(s,id,1000);assert.equal(s.staff[id].xp,1050);
  assert.equal(g.staffStats(s,id).lv,21);assert.equal(g.staffStats(s,id).progress,0);
}
{
  const s=fresh(20),b=enter(s,18),me=own(s,'bloom',1,950);
  assert(g.staffAssign(s,'bloom','식당'));assert(g.staffToggleCrew(s,'bloom'));
  s.keeper.exp=g.keeperNeed(20)-1;
  assert(g.battleStart(s));b.foe.hp=0;g.battleEarn(s);
  assert.equal(s.keeper.lv,21);assert.equal(me.xp,950);
  assert.equal(me.place,'식당');assert.deepEqual(b.crew,['bloom']);
  assert(g.battleProceed(s));assert(g.battleStart(s));b.foe.hp=0;g.battleEarn(s);
  assert.equal(me.xp,1050);assert.equal(g.staffStats(s,'bloom').progress,0);
}
for(const lv of [1,2,99,199,200]){
  const s=fresh(lv),me=own(s,'knight');
  g.staffGain(s,'knight',100000);
  assert.equal(me.xp,5*lv*(lv-1)/2);assert.equal(g.staffStats(s,'knight').lv,lv);
  assert.equal(g.staffStats(s,'knight').progress,0);
}
for(const [id,star,minute,percent,yieldCount] of [['bloom',1,420,90,1],['bloom',2,420,85,1],['bloom',3,420,85,1],
 ['dusk',1,1260,100,3],['dusk',2,1259,100,1],['dusk',2,1260,70,3],['dusk',3,419,70,3],['dusk',3,420,100,1]]){
  let s=fresh();own(s,id,star);g.staffAssign(s,id,'농장');
  const seed=g.FARM_SEEDS[0];s.guestWorld.items[seed.id]=1;
  assert(g.plantFarm(s,seed.id,minute,now));assert.equal(s.farmPlot.readyAt-now,percent*hour/100);
  g.staffAssign(s,id,'');s=reload(s);
  assert.equal(g.harvestFarm(s,now+12*hour).amount,yieldCount);
  assert.equal(g.harvestFarm(s,now+12*hour),null);
}
{
  let s=fresh();own(s,'dusk',2);g.staffAssign(s,'dusk','농장');
  const total=()=>Object.entries(s.guestWorld.items).reduce((a,[id,n])=>a+(id.startsWith('crop:')?n:0),0);
  const midnight=Date.UTC(2026,11,26,15);
  g.staffJobs(s,s.t,midnight-1);assert.equal(total(),5);
  g.staffAssign(s,'dusk','');g.staffAssign(s,'dusk','농장');s=reload(s);g.staffJobs(s,s.t,midnight-1);assert.equal(total(),5);
  g.staffJobs(s,s.t,midnight);assert.equal(total(),10);
}
{
  let s=fresh();own(s,'bloom');g.staffAssign(s,'bloom','농장');
  const pref=s.staffAuto.농장,key=g.FARM_SEEDS[0].id;
  s.guestWorld.items[key]=100;g.staffJobs(s,0,now);assert(!s.farmPlot);
  pref.enabled=true;pref.blocked=[key];g.staffJobs(s,0,now);assert(!s.farmPlot);
  pref.blocked=[];pref.grades=['고급'];g.staffJobs(s,0,now);assert(!s.farmPlot);
  pref.grades=['일반'];s=reload(s);
  const start=s.t;
  const result=g.advance(36*hour,true,undefined,now);
  assert.equal(result.ms,8*hour);assert.equal(s.t-start,8*hour);
  assert.equal(s.staff.bloom.xp,80);assert.equal(s.guestWorld.items[key],73);
  assert.equal(s.farmPlot.readyAt-now,18*60000);
  g.staffWork(s,300000);s=reload(s);g.staffWork(s,3299999);assert.equal(s.staff.bloom.xp,80);g.staffWork(s,1);assert.equal(s.staff.bloom.xp,90);
}
{
  let s=fresh();own(s,'bloom');g.staffAssign(s,'bloom','식당');
  const r=g.RECIPE_CATALOG[0],cfg=s.staffAuto.식당;
  s.gold=100000;s.guestWorld.recipes=[r.id];
  for(const m of r.materials)s.guestWorld.items[m.id]=2*m.amount;
  cfg.enabled=true;cfg.blocked=[r.materials[0].id];g.staffJobs(s,0,now);
  assert(!s.cookingRecipe);cfg.blocked=[];g.staffJobs(s,0,now);
  assert.equal(s.cookingRecipe,r.id);s=reload(s);g.advance(2*r.ms,true,undefined,now);
  assert.equal(s.preparedDishes[r.id],2);assert.equal(s.gold,100000-2*r.gold);
  assert(s.dishDisplay.includes(r.id));assert(!s.cookingRecipe);
  g.takePreparedDish(s,r.id);g.takePreparedDish(s,r.id);assert(s.staffAlerts.includes('식당'));
}
// 예전 F 진행분은 보상 중복 없이 E로 이동하고, 이미 시작한 E·D는 이어 간다.
{
  const old=fresh(),b=enter(old,4,2);
  old.battleGuideDone=false;
  b.skills=['punch'];b.board[2]={id:'sword',level:2};
  assert(g.battleStart(old));
  const s=reload(old);
  assert(s.battleGuideDone);
  assert.deepEqual([s.battle.site,s.battle.stage,s.battle.phase,s.battle.foe],[sites[18].id,1,'ready',null]);
  assert.deepEqual([s.battle.board,s.battle.skills,s.gold,s.innTickets],[b.board,b.skills,old.gold,old.innTickets]);
  assert.deepEqual(reload(s).battle,s.battle);
  for(const index of [21,42]){
    const later=fresh();enter(later,index,2);assert(g.battleStart(later));
    assert.deepEqual(reload(later).battle,later.battle);
  }
  const win=fresh(),boss=enter(win,2,5);
  assert(g.battleStart(win));boss.foe.hp=0;g.battleEarn(win);
  const pending=reload(win),offer=boss.offer;
  assert(g.battleProceed(pending));assert(g.battleChoose(pending.battle,true));
  assert(pending.battle.skills.includes(offer));assert.equal(pending.battle.site,sites[18].id);
}
// 직원이 있어도 F에서는 출전할 수 없다. 여관 레벨과 관계없이 첫 E부터 편성한다.
{
  const s=fresh(),b=enter(s,0);
  own(s,'knight',2).pieces=17;
  assert(g.staffAssign(s,'knight','농장'));assert(g.canDrawStaff(s));
  for(let n=0;n<18;n++){
    enter(s,n);assert.equal(g.crewLimit(b),0);assert(!g.staffToggleCrew(s,'knight'));
  }
  enter(s,18);b.cleared[sites[5].id]=4;
  assert.equal(g.crewLimit(b),0);assert(!g.staffToggleCrew(s,'knight'));
  s.inn=7;enter(s,18);
  assert(g.canDrawStaff(s));
  assert(g.staffToggleCrew(s,'knight'));assert(g.battleStart(s));assert(b.aid.team.knight);
  assert(!g.staffToggleCrew(s,'knight'));
  const restored=reload(s);
  assert.equal(restored.inn,7);assert.deepEqual(restored.battle.crew,['knight']);assert(restored.battle.aid.team.knight);
  assert.deepEqual(restored.staff.knight,s.staff.knight);
  assert(g.battleLose(restored.battle,true)&&g.staffToggleCrew(restored,'knight'));
  assert.deepEqual(restored.battle.crew,[]);
  assert.equal(g.summonLimit({site:sites[39].id}),30);
}
// 여관 6레벨. 마지막 F 보스 처치와 보상 선택을 거쳐 E에 들어가자마자 편성 가능.
{
  const s=fresh(),b=enter(s,17,5);
  s.inn=6;own(s,'knight');
  b.cleared[b.site]=4;
  assert(!g.staffToggleCrew(s,'knight'));
  assert(g.battleStart(s));b.foe.hp=0;g.battleEarn(s);
  assert.equal(b.cleared[sites[17].id],5);
  assert(g.staffOpen(s)&&g.canDrawStaff(s));assert.equal(g.crewLimit(b),0);
  assert(g.battleProceed(s));assert(g.battleChoose(b,false));
  assert.equal(b.site,sites[18].id);assert.equal(b.stage,1);assert.equal(g.crewLimit(b),1);
  assert(g.staffToggleCrew(s,'knight'));assert(g.battleStart(s));assert(b.aid.team.knight);
}
// 기존 F 완료 기록을 살려 45곳 225스테이지를 진행한다. 인원이 없어도 입장, 첫 승리만 보상.
{
  let s=fresh(100);s.inn=6;
  s.battle.site=sites[17].id;s.battle.phase='done';s.battle.stage=5;
  s.battle.cleared=Object.fromEntries(sites.slice(0,18).map(r=>[r.id,5]));
  s=reload(s);assert.equal(s.battle.site,sites[18].id);
  assert.equal(s.inn,6);assert(g.staffOpen(s)&&g.canDrawStaff(s));assert.equal(g.crewLimit(s.battle),1);
  let stages=0;
  for(let i=18;i<63;i++){
    const site=sites[i],e=i<39,base=e?470+(i-18)*8:850+(i-39)*15;
    assert.equal(site.rank,e?'E':'D');assert.equal(!!site.bossBonus,e);
    assert.equal(g.crewLimit(s.battle),i<32?1:i<53?2:3);
    for(let stage=1;stage<=5;stage++){
      const m=g.battleMonster(site,stage);assert.equal(m.slots,e&&(stage===5||stage===4&&i>=23||i>=36)?1:0);
      assert.equal(s.battle.site,site.id);assert(g.battleStart(s));assert(!s.battle.aid);
      const b=s.battle,amount=Math.floor(base*(stage<4?40:stage===4?60:100)/100);
      assert.equal(b.foe.hp,m.hp);assert.equal(b.stage,stage);assert(m.attack>0);
      const bag={...s.guestWorld.items};
      if(site.dragon&&stage===5){
        b.foe.hp=0;g.battleEarn(s);assert.equal(b.foe.hp,1250);assert(!b.reward);assert.equal(b.effects.frozen.length,10);
      }
      b.foe.hp=0;g.battleEarn(s);assert.equal(b.reward.exp,amount);
      assert(b.reward.gold>0);assert.equal(b.reward.items.length,site.items.length?(stage===5?3:stage===4?2:1):0);
      if(e&&stage===5){assert.deepEqual(b.reward.bonus,site.bossBonus);assert.ok(b.reward.chest);}
      else assert(!b.reward.bonus&&!b.reward.chest);
      assert.equal(b.pendingChests.length,0);
      if(stage===5)s=reload(s);
      for(const id of new Set(b.reward.items)){
        assert.equal(s.guestWorld.items[id],(bag[id]||0)+b.reward.items.filter(key=>key===id).length,id);
      }
      assert(g.battleProceed(s));
      if(stage===5)assert(g.battleChoose(s.battle,false));
      stages++;
    }
  }
  assert.equal(stages,225);assert.equal(reload(s).battle.phase,'done');
}
function fight(id,lv=100,star=2,stage=1){
  const s=fresh(lv),b=enter(s,62,1);
  own(s,id,star,99500);assert(g.staffToggleCrew(s,id));assert(g.battleStart(s));
  assert(!g.staffToggleCrew(s,id));
  if(stage>1){b.phase='ready';b.stage=stage;b.foe=null;assert(g.battleStart(s));}
  return s;
}
{
  let s=fight('dusk');
  for(let t=1;t<=3;t++){assert(g.battlePass(s.battle));g.battleMonsterTurn(s.battle);}
  s=reload(s);const b=s.battle;assert.equal(b.aid.turn,3);
  const attack=g.battleMonster(sites[62],1).attack,hp=b.hp,left=b.foe.hp;
  assert(g.battlePass(b));const action=g.battleMonsterTurn(b);
  assert.equal(b.hp,hp);assert.equal(action.hit,0);assert.equal(b.foe.hp,left-attack);
  b.shield=100;
  for(const [turn,roll,extra] of [[4,.2999,1],[4,.30,0],[1,.02,1],[1,.7,0]]){
    const mana=b.mana;b.aid.turn=turn;b.foe.hp=3500;
    assert.equal(g.staffRound(b,attack,()=>roll),0);assert.equal(b.mana,mana+extra);
  }
}
for(const stage of [1,4,5]){
  const s=fight('dusk',100,2,stage),b=s.battle;
  const max=b.foe.hp;b.foe.hp-=10;b.aid.turn=7;
  assert(g.battlePass(b));const action=g.battleMonsterTurn(b);
  assert(action.ultimate);
  assert.equal(b.foe.hp,stage===1?0:max-10-Math.floor(max*(stage===4 ? .5 : .3))-g.battleMonster(sites[62],stage).attack);
  if(stage===1){assert.equal(b.phase,'won');assert.equal(b.reward.exp,478);assert(!g.battleMonsterTurn(b));}
}
// 같은 보스와 싸울 때 8턴과 16턴 모두 발동하고, 다음 차례에 발동 표시가 남지 않는다.
for(const star of [2,3]){
  const s=fight('dusk',100,star,5),b=s.battle;
  for(const turn of [8,9,16,17]){
    b.aid.turn=turn-1;b.hp=b.aid.max;
    assert(g.battlePass(b));
    const action=g.battleMonsterTurn(b);
    assert.equal(action.ultimate,turn%8===0);
    assert.equal(action.assist.includes('아브라케다브라'),turn%8===0);
    assert.equal(b.aid.ultimate,false);
  }
}
for(const [lv,star] of [[99,2],[100,1],[60,1],[40,1],[37,1],[36,1]]){
  const s=fight('dusk',lv,star,5),b=s.battle;
  for(let turn=4;turn<=12;turn++){
    b.foe.hp=3500;
    const before=b.foe.hp;b.aid.turn=turn;const hit=g.staffRound(b,44,()=>1);
    assert(!b.aid.ultimate);assert.equal(hit,turn%4===0&&lv>=60?0:44);
    assert.equal(before-b.foe.hp,(turn%4===0&&lv>=60?44:0)+(turn%5<=2&&lv>=40?Math.floor(g.staffStats(s,'dusk').atk*.5):0));
  }
}
{
  const s=fresh(100),b=enter(s,18);own(s,'bloom');
  assert(g.staffAssign(s,'bloom','식당'));assert(g.staffToggleCrew(s,'bloom'));
  own(s,'dusk');assert(!g.staffToggleCrew(s,'dusk'));
  assert(g.battleStart(s));b.foe.hp=1;b.aid.turn=2;
  g.battlePass(b);g.battleMonsterTurn(b);
  assert.equal(s.staff.bloom.xp,188);assert.equal(s.staff.bloom.place,'식당');
  b.phase='ready';b.foe=null;assert(g.battleStart(s));b.foe.hp=0;g.battleEarn(s);
  assert.equal(b.reward.exp,0);assert.equal(s.staff.bloom.xp,188);
}
for(const row of g.STAFF){
  const s=fight(row.id,100,3,5),b=s.battle;
  for(let t=1;t<=16;t++){
    b.foe.hp=3500;b.hp=50;b.aid.turn=t;
    const hit=g.staffRound(b,43,()=>.1);
    assert(Number.isSafeInteger(hit)&&hit>=0&&hit<=43,row.id);
    assert(Number.isSafeInteger(b.foe.hp)&&b.foe.hp>=0&&Number.isSafeInteger(b.hp),row.id);
  }
}
{
  const s=fresh(),dish=g.RECIPE_CATALOG[0];
  own(s,'hero1',2);g.staffAssign(s,'hero1','온천');
  assert.equal(g.staffServiceChance(s,{id:'hot-spring'}),.13);
  g.staffAssign(s,'hero1','식당');assert.equal(g.nextEnhanceChance(s),.515);
  own(s,'h001');g.staffAssign(s,'h001','온천');
  const stay={left:hour,total:hour,kind:'service',extraRolls:0,welcome:true};
  g.beginService(g.GUESTS[0],stay,g.HOT_SPRING);
  assert.equal(stay.service.ratePerBlock,8);
  own(s,'wolf');g.staffAssign(s,'h001','');g.staffAssign(s,'wolf','온천');
  withRoll(.19,()=>assert.equal(g.staffBath(s,{id:'hot-spring',started:0,until:600000,ratePerBlock:9}),9));
  withRoll(.20,()=>assert.equal(g.staffBath(s,{id:'hot-spring',started:0,until:600000,ratePerBlock:9}),0));
  own(s,'novice');g.staffAssign(s,'novice','찜질방');
  assert.equal(g.staffServiceChance(s,{id:'sauna'}),.01);
  own(s,'wizard');g.staffAssign(s,'hero1','');g.staffAssign(s,'wizard','식당');
  assert.equal(g.kitchenDuration(dish),Math.round(dish.ms*.97));
}
{
  const s=fight('bloom',60,3,5),b=s.battle,p=g.staffStats(s,'bloom');
  b.hp=20;
  for(let t=3;t<=5;t++){
    b.aid.turn=t;
    const before=b.foe.hp;
    g.staffRound(b,10);
    assert.equal(before-b.foe.hp,Math.floor(p.atk*(t===3 ? .8 : t===4?1.3:0)));
  }
  assert.equal(b.hp,20+Math.floor(p.hp*.08));
}
console.log('직원 뽑기 확인 끝 · 22명 · 확률 10000구간 · 진화/배치/일일 보상 · 36시간 이탈 · E·D 225스테이지 · 반사/빙의/지속 피해/궁극기');
// 별별 계수와 턴, 마지막 소수점 처리, 1회 구출과 기상 턴을 저장 후에도 확인한다.
for(const star of [1,2,3]){
  const run=(id,t,atk=100,roll=1,lv=100)=>{
    const s=fight(id,lv,star,5),b=s.battle,a=b.aid,p=a.team[id];
    b.hp=a.max;b.foe.hp=3000;a.turn=t;
    const hit=g.staffRound(b,atk,()=>roll);
    return {s,b,p,a,hit,dealt:3000-b.foe.hp};
  };
  const at=(x,y,z)=>[x,y,z][star-1];
  const ghost=at(.2,.3,.4);
  assert.equal(run('ghost',5,80,ghost-.001).hit,0);
  assert.equal(run('ghost',5,80,ghost).hit,80);
  assert.equal(run('wolf',1).hit,at(70,55,40));
  assert.equal(run('pirate',4).hit,at(80,70,60));
  assert.equal(run('hero3',6).hit,at(70,60,50));
  const granny=run('granny',4);
  assert.equal(g.staffOwnerHit(granny.b,100),at(110,115,120));
  assert.equal(g.staffOwnerHit(granny.b,100),100);
  const idol=run('idol',5);idol.a.turn++;
  assert.equal(g.staffOwnerHit(idol.b,100),at(120,130,140));
  const brave=run('hero2',1);brave.b.hp=1;
  assert.equal(g.staffOwnerHit(brave.b,100),at(115,122,130));
  const cover=run('hero4',7);assert.equal(cover.hit,0);
  assert.equal(cover.a.flat,7+at(3,2,1));
  for(const [id,t,coef] of [['knight',4,.10],['bear',5,.15]]){
    const r=run(id,t);
    assert.equal(r.hit,100-Math.floor(r.p.hp*coef+1e-8));
  }
  for(const [id,t,coef] of [['novice',3,.5],['wizard',5,3],['trainer',3,1],['trainer',5,2.5],['hero3',5,1.5],['hero4',3,.9],['hunter',4,1],['pirate',5,4]]){
    const r=run(id,t,10,.4999);
    assert.equal(r.dealt,Math.floor(r.p.atk*coef+1e-8),id);
  }
  assert.equal(run('pirate',5,10,.5).dealt,0);
  const ron=fight('hero1',100,star,5),b=ron.battle;
  b.hp=1;b.aid.turn=4;b.aid.stacks=3;
  assert.equal(g.staffRound(b,50),0);
  const later=reload(ron).battle,a=later.aid;
  assert(a.savedOwner&&a.fallen);assert.equal(a.riseTurn,at(0,10,8));
  for(let t=5;t<=10;t++){
    a.turn=t;const before=later.foe.hp;
    assert.equal(g.staffRound(later,50),50);
    assert.equal(a.fallen,star===1||t<at(0,10,8));
    assert.equal(before-later.foe.hp,t===10&&star>1?Math.floor(a.team.hero1.atk*.8):0);
  }
}
{
  const b=fight('hero1',100,1,5).battle;
  for(const [i,ratio] of [.8,1,1.2,1.4,1.6,1.6].entries()){
    b.aid.turn=5*(i+1);const hp=b.foe.hp;g.staffRound(b,1);
    assert.equal(hp-b.foe.hp,Math.floor(b.aid.team.hero1.atk*ratio+1e-8));
  }
}
// E 21곳은 등급별 배율 없이 기획표에 있는 여섯 정수값을 그대로 쓴다.
const eStats=[
    [580,870,1450,8,12,16],[600,900,1500,8,12,16],[610,920,1530,8,12,16],
    [630,950,1580,8,12,16],[650,980,1760,9,14,18],[640,960,1600,9,14,18],
    [660,990,1650,9,14,18],[680,1020,1700,9,14,18],[690,1040,1730,9,14,18],
    [710,1070,1920,10,15,20],[740,1110,1850,10,15,20],[760,1140,1900,10,15,20],
    [780,1170,1950,10,15,20],[800,1200,2160,10,15,20],[700,1050,1750,15,23,30],
    [720,1080,1800,15,23,30],[740,1110,1850,16,24,32],[760,1140,2050,16,24,32],
    [810,1220,2030,16,24,32],[830,1250,2080,17,26,34],[860,1290,1250,17,26,37]
  ];
// 노션 E등급 개별 모험지 기준. 첫 승리 보상은 재도전 때 다시 지급하지 않는다.
const eTotals={gold:0,bonus:0,exp:0,items:0};
for(const [n,stats] of eStats.entries()){
  const site=sites[n+18];
  assert.equal(g.summonLimit({site:site.id}),20);
  assert.equal(site.dragon,site.id==='first-commission');
  for(let stage=1;stage<=5;stage++){
    const i=Math.max(0,stage-3),enemy=g.battleMonster(site,stage);
    const b={site:site.id,stage,cleared:{}},prize=g.battlePrize(b);
    assert.deepEqual([enemy.hp,enemy.attack],[stats[i],stats[i+3]],site.name);
    assert.equal(prize.count===0,[2,10,14].includes(n+1));
    eTotals.gold+=prize.gold;eTotals.bonus+=prize.bonus?.amount||0;
    eTotals.exp+=prize.exp;eTotals.items+=prize.count;
    b.cleared[site.id]=5;
    assert.deepEqual(g.battlePrize(b),{gold:0,count:0,exp:0});
  }
}
assert.deepEqual(eTotals,{gold:31005,bonus:39500,exp:32308,items:144});
function encounter(n,stage=5,ids=[]){
  const s=fresh(54),b=enter(s,17+n,stage);
  for(const id of ids){own(s,id,1,99500);b.crew??=[];b.crew.push(id);}
  assert(g.battleStart(s));return s;
}
function pass(s){assert(g.battlePass(s.battle));return g.battleMonsterTurn(s.battle);}
function cast(s,...ids){
  const b=s.battle;
  b.skills=[...new Set(ids.filter(id=>id!=='sword'))];
  b.queue=ids.map(id=>({id,level:1}));assert(g.battlePass(b));
  const actions=[];
  while(b.phase==='casting')actions.push(g.battleUse(s));
  return actions;
}
// F 고급 → E 일반과 E의 모든 등급 경계. 승리 보상을 이미 받은 마력과 판을 넘긴다.
for(const n of [17,22,27,31,35])for(const mana of [12,45]){
  const s=fresh(),b=enter(s,n,5);
  b.hp=10;assert(g.battleStart(s));b.foe.hp=0;g.battleEarn(s);
  b.mana=mana;b.crewTurn=12;b.board[12]={id:'axe',level:3};
  assert(g.battleProceed(s)&&g.battleChoose(b,false));
  assert.equal(b.mana,Math.max(30,mana));assert(!b.crewTurn);
  assert.deepEqual(b.board[12],{id:'axe',level:3});
  assert.equal(b.site,sites[n+1].id);assert(g.battleStart(s));assert(b.hp>10);
}
for(const skills of [[],['whirl']]){
  const {battle:b}=encounter(1,1);
  b.skills=skills;
  for(const [r,ids] of (skills.length?
    [[.39999,['sword','axe','bow']],[.4,['shield','helm','armor']],[.69999,['shield','helm','armor']],[.7,skills]]:
    [[.54999,['sword','axe','bow']],[.55,['shield','helm','armor']]])){
    b.board.fill(null);assert(withRoll(r,()=>g.battleSummon(b)));
    assert(ids.includes(b.board.find(Boolean).id));
  }
}
// 40개 스킬에 대해 예고 턴 저장, 발동 시점, 일반 공격 대체와 스킬별 효과를 확인한다.
{
  const seen=new Set();
  for(let n=1;n<=21;n++)for(const stage of [1,4,5]){
    const m=g.battleMonster(sites[n+17],stage);
    for(const enemy of m.names){
      const move=g.E_MOVES[enemy];if(!move||seen.has(enemy))continue;
      seen.add(enemy);
      let s=encounter(n,stage),b=s.battle;
      // 강해진 적의 일반 공격과 스킬을 연달아 받아도 효과를 검사할 수 있게 한다.
      b.hp=300;b.foe.name=enemy;b.foe.hp-=500;b.effects.turn=move.every-2;
      assert.equal(g.nextMove(b),null);assert.equal(pass(s).hit,m.attack);
      s=reload(s);b=s.battle;assert.equal(g.nextMove(b),move);
      const hp=b.foe.hp,hit=pass(s).hit;
      assert.equal(hit,Math.floor(m.attack*(move.power||0))*(move.hits||1)+Math.floor(m.attack*(move.dot||0)),enemy);
      assert.equal(b.foe.hp,hp+Math.floor(m.hp*(move.heal||0)/100));
      assert.equal(b.effects.ward,Math.floor(m.hp*(move.ward||0)/100));
      assert.equal(b.effects.rage,move.rage?1:0);
      assert.equal(b.effects.weak,move.weaken||0);
      assert.equal(b.effects.burnLeft,move.dot?2:0);
      assert.equal(g.nextMove(b),null);
    }
  }
  assert.equal(seen.size,39);assert.equal(Object.keys(g.E_MOVES).length,40);
}
{
  const first=encounter(21);
  assert.equal(pass(first).name,'잠에서 깬 새끼 드래곤');
  let s=encounter(21),b=s.battle;
  const mana=b.mana,gold=s.gold,hp=b.hp;
  b.foe.hp=1;b.board[0]={id:'sword',level:1};b.effects.ward=0;
  cast(s,'sword','sword');
  assert.equal(b.phase,'player');assert.equal(b.queue.length,0);assert.equal(b.foe.hp,1250);
  assert.equal(b.mana,mana);assert.equal(s.gold,gold);assert.equal(b.hp,hp);assert(!b.reward);
  assert.equal(b.effects.frozen.length,10);
  for(let t=1;t<=15;t++){
    b.shield=100;
    if(t===4){assert.equal(g.nextMove(b).name,'얼음 숨결');b.hp=100;b.shield=0;}
    const action=pass(s);
    assert.equal(action.name,'새끼 서리 드래곤');
    assert.equal(action.hit,t===4?92:0);
    if(t===4)assert.equal(action.assist,'새끼 서리 드래곤의 얼음 숨결!');
    assert.equal(b.foe.name,'잠에서 깬 새끼 드래곤');
    assert.equal(new Set(b.effects.frozen).size,Math.min(30,10+10*Math.floor(t/5)));
  }
  s=reload(s);b=s.battle;
  assert.equal(b.effects.frozen.length,30);
  const resumed=reload(s);resumed.battle.shield=100;
  assert.equal(pass(resumed).name,'새끼 서리 드래곤');
  assert.equal(resumed.battle.foe.name,'잠에서 깬 새끼 드래곤');
  const [i,j]=b.effects.frozen,k=b.board.findIndex((v,n)=>!b.effects.frozen.includes(n));
  const tile={id:'sword',level:1};
  b.board[i]=tile;b.board[k]=tile;b.board[j]={id:'armorChest',remaining:3};
  assert(!g.battleQueue(b,i));assert(!g.battleMove(b,i,'trash'));assert(!g.battleMove(b,k,i));
  assert.equal(g.battleOpenChest(b,j),-1);assert(g.battleSort(b));
  assert.equal(b.board[i],tile);assert.equal(b.board[j].remaining,3);
  b.board.forEach((v,n)=>{if(!b.effects.frozen.includes(n))b.board[n]=tile;});
  assert(!g.battleSummon(b));assert.equal(b.mana,mana+75);
  const tickets=s.innTickets,draw=s.costume.tickets;
  b.foe.hp=1;cast(s,'sword');
  assert.equal(b.phase,'won');assert(!b.effects);assert.deepEqual(b.board[i],tile);
  assert.equal(b.mana,mana+75+10);assert.equal(s.innTickets,tickets+1);assert.equal(s.costume.tickets,draw+1);
  assert.equal(s.gold,gold+4000);assert.equal(b.reward.exp,630);
  const saved=reload(s);
  assert.equal(saved.innTickets,tickets+1);assert.equal(saved.costume.tickets,draw+1);
  assert.deepEqual(saved.battle.reward,b.reward);
}
// 강타, 연타, 지연 공격, 지속 회복, 해제, 분신과 체력 경계를 검사한다.
{
  for(const [id,hp,amount] of [['whirl',27,201],['flurry',27,195],['cliff',27,201],['cliff',26,402]]){
    const s=encounter(1),b=s.battle,before=b.foe.hp;
    b.hp=hp;cast(s,id);assert.equal(before-b.foe.hp,amount);
  }
  const s=encounter(1),b=s.battle,hp=b.foe.hp;
  b.effects.weak=40;cast(s,'will','shadow','sword');
  assert.equal(b.effects.weak,0);assert.equal(hp-b.foe.hp,100);
  g.battleMonsterTurn(b);assert.equal(b.effects.shadow,0);assert.equal(b.effects.will,20);
  pass(s);assert.equal(b.effects.will,0);
  b.hp=15;const before=b.foe.hp;cast(s,'charge','charge','breathe');
  assert.equal(b.foe.hp,before);assert.equal(b.hp,17);
  const saved=reload(s);saved.battle.shield=100;g.battleMonsterTurn(saved.battle);
  assert.equal(saved.battle.foe.hp,before-504);assert.equal(saved.battle.hp,19);
  saved.battle.shield=100;pass(saved);assert.equal(saved.battle.hp,21);
}
{
  // 같은 등급에서 모험지를 넘으면 벌떡과 턴 수만 이어지고, 등급이 바뀌면 체력과 부족한 마력을 채운다.
  for(const n of [1,5]){
    const s=encounter(n,5,['bear']),b=s.battle;
    b.aid.turn=12;b.aid.bear=true;b.aid.shock=true;b.hp=11;b.mana=5;b.foe.hp=0;
    g.battleEarn(s);assert(g.battleProceed(s)&&g.battleChoose(b,false));
    const next=reload(s);assert(g.battleStart(next));
    assert.equal(next.battle.hp,n===1?29:90);assert.equal(next.battle.mana,n===1?15:30);
    assert.equal(next.battle.aid.turn,n===1?12:0);assert.equal(next.battle.aid.bear,n===1);
    assert(!next.battle.aid.shock);
    assert(g.battleLose(next.battle,true));assert(g.battlePrepare(next)&&g.battleStart(next));
    assert(!next.battle.aid.bear);assert.equal(next.battle.mana,30);
  }
}
{
  const s=encounter(2,5,['hunter']),b=s.battle;
  b.aid.turn=3;b.effects.turn=4;b.foe.hp-=400;
  const before=b.foe.hp;assert.equal(pass(s).hit,0);
  assert.equal(b.aid.enemy.trap,0);assert.equal(b.foe.hp,before+150);
  const t=encounter(7,5,['hunter']),c=t.battle;
  c.aid.turn=3;c.effects.turn=4;
  const hp=c.foe.hp;assert.equal(pass(t).hit,9);
  assert.equal(hp-c.foe.hp,Math.floor(c.aid.team.hunter.atk));
  c.cleared[c.site]=5;c.foe.hp=0;withRoll(0,()=>g.battleEarn(t));
  assert(!c.reward.farm&&!c.reward.bonus&&!c.reward.chest);assert.equal(c.reward.exp,0);
}
// 회복 연출은 직원 편성과 관계없이 실제로 채워진 적 체력만 표시한다.
for(const crew of [[],['novice']]){
  for(const missing of [300,24,0]){
    const s=encounter(2,5,crew),b=s.battle;
    const hp=b.hp,full=b.foe.hp;
    b.effects.turn=4;b.foe.hp-=missing;
    const action=pass(s),healed=Math.min(missing,150);
    assert.equal(action.noStrike,true);assert.equal(action.hit,0);
    assert.equal(action.foeHeal??0,healed);
    assert.equal(b.foe.hp,full-missing+healed);assert.equal(b.hp,hp);
  }
}
// 공격하지 않은 적에게는 이번 턴에 발동한 방어·약화도 남기지 않는다.
{
  const guards=[['bear',5],['knight',4],['hero4',7],['pirate',4],['hero3',6]];
  const expired=(a,id)=>{
    assert.equal(a.block,0,id);assert.equal(a.cover,false,id);assert.equal(a.enemy.weak,0,id);
    assert.equal(a.enemy.trap,0,id);assert.equal(a.flat,0,id);assert.equal(a.enemy.first,true,id);
  };
  for(const [id,turn] of guards){
    const s=encounter(2,5,[id]),b=s.battle;
    b.aid.turn=turn-1;b.effects.turn=4;b.foe.hp-=400;
    const action=pass(s);
    assert.equal(action.hit,0,id);assert.equal(action.noStrike,true,id);expired(b.aid,id);
    const saved=reload(s);expired(saved.battle.aid,id);
    for(const copy of [s,saved]){
      const next=pass(copy);
      assert.equal(next.hit,g.battleMonster(sites[19],5).attack,id);
      assert.equal(next.blocked,0,id);assert.equal(copy.battle.aid.flat,0,id);
    }
    for(const [cancel,period,title] of [['ghost',5,'으스스한 한숨'],['hacker',4,'강제 종료']]){
      const c=encounter(16,1,[id,cancel]),active=c.battle.aid;
      let t=turn;while(t%period)t+=turn;
      active.turn=t-1;
      const stopped=withRoll(0,()=>pass(c));
      assert(stopped.assist.includes(title),id);assert(stopped.noStrike);
      assert.equal(stopped.hit,0);assert.equal(stopped.blocked,0);
      assert(stopped.staff.skip&&stopped.staff.notes.includes(title));
      assert.equal(stopped.staff.enemyText,'');
      expired(active,id);expired(reload(c).battle.aid,id);
      assert.equal(pass(c).hit,g.battleMonster(sites[33],1).attack,id);
    }
  }
  // 보호막·분노·약화 전용 턴에는 이전에 저장해 둔 표시도 만료된다.
  for(const [n,turn] of [[4,5],[5,4],[6,4]]){
    const s=encounter(n,5,['wolf']),b=s.battle;
    b.effects.turn=turn-1;Object.assign(b.aid,{block:10,cover:true});
    Object.assign(b.aid.enemy,{weak:.3,trap:12});
    assert.equal(pass(s).hit,0);expired(b.aid,'wolf');
    const next=pass(reload(s));
    assert(next.assist.includes('경계의 울음'));assert(next.hit>0);
    // 약해진 만큼은 보호막이 막은 피해로 세지 않는다.
    assert.equal(next.blocked,0);
  }
  // 할퀴기·독니·가루 뿌리기는 지속 피해만 주어도 공격이다.
  for(const [n,stage,turn] of [[7,5,5],[13,5,4],[18,4,5]]){
    const s=encounter(n,stage,['hero4']),b=s.battle;
    b.aid.turn=6;b.effects.turn=turn-1;
    const action=pass(s);
    assert(!action.noStrike);assert(action.assist.includes('대신 밟히기'));
    assert.equal(action.hit,0);assert(action.blocked>0);assert.equal(b.aid.flat,10);
    assert(!b.aid.cover);assert(!b.aid.enemy.first);
  }
  const knight=encounter(7,5,['knight']);
  knight.battle.aid.turn=3;knight.battle.effects.turn=4;
  const cut=pass(knight);
  assert(cut.blocked>0);assert.equal(knight.battle.aid.block,0);assert(!cut.noStrike);
  // 직원이 적을 먼저 쓰러뜨린 경우에는 기존 정산을 유지한다.
  const done=encounter(16,1,['knight','pirate']),b=done.battle,a=b.aid;
  b.foe.hp=1;a.turn=3;
  const finished=pass(done);
  assert(!finished.noStrike&&finished.staff.skip);assert.equal(finished.staff.foeHp,0);
  assert.equal(b.phase,'won');assert(a.block>0&&a.enemy.weak>0);
}
console.log('E 전투 OK · 126개 능력치 · 몬스터 스킬 40종 · 주인 스킬 7종 · 등급 전환 · 드래곤과 빙결 저장 및 보상');
