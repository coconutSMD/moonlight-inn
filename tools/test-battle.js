// node tools/test-battle.js — 게임이 실제로 쓰는 LOGIC 구역과 저장 변환을 검사한다.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../dev/index.html'),'utf8');
const logic=html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
let seed=42;
const math=Object.create(Math);
math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
const sim=new Function('Math',logic+`
  // 이 시험은 F등급 전투 자체를 검증한다. 개발판 자동 완료는 test-staff.js에서 검증한다.
  completeDevRankF=()=>{};
  const GAME_VERSION=DEV_VERSION;
  return {newState,parseSave,keeperStats,keeperFrom,keeperBonuses,BATTLE_SITES,BATTLE_SKILLS,battleMonster,battlePrepare,battleStart,
    battleSummon,battleMove,battleSort,battleQueue,battleUnqueue,battleUse,battlePass,battleMonsterTurn,battleLose,battleProceed,battleChoose,battleOffer,
    battleValid,battlePrize,battleRecharge,battleRecover,restoreBattle,BATTLE_ENEMY_FRAME,battleFoeName,frostFit,dragonIntroDue,
    battleGuideDue,battlePractice,finishBattleGuide,RECIPE_CATALOG,battleOpenChest,battleIsChest};
`)(math);
const {BATTLE_SITES:sites,BATTLE_SKILLS:skills}=sim;
{
  // 준비 화면의 정보창은 현재 스킬의 전투 수치만 읽고, 배울 때의 선택 버튼은 넣지 않는다.
  const render=new Function('asset','esc',html.slice(html.indexOf('const BT_ROWS='),html.indexOf('function openBattleSkill('))+'\nreturn btSkillInfo;')(String,String);
  for(const skill of sim.BATTLE_SKILLS){
    const before=JSON.stringify(skill),info=render(skill);
    assert.equal(JSON.stringify(skill),before);
    assert(info.includes(skill.grade+' · '+skill.type+' 스킬')&&info.includes(skill.desc));
    assert(!info.includes('<button')&&!info.includes('undefined'));
    assert.deepEqual([...info.matchAll(/<th scope="col">(\d)레벨<\/th>/g)].map(m=>+m[1]),[1,2,3,4,5]);
    const cells=[...info.split('</tr>')[1].matchAll(/<td>(?:<img [^>]+>)?([^<]+)<\/td>/g)].map(m=>m[1]);
    assert.deepEqual(cells,skill.values.map(n=>skill.type==='공격'||skill.id==='thorns'?'×'+n:skill.id==='doping'?'+'+n:n+'%'),skill.id);
    if(skill.hits)assert(info.includes(skill.hits+'회 공격'));
    const images=[...info.matchAll(/<img alt="" src="([^"]+)">/g)].map(m=>m[1]);
    const folder=fs.existsSync(path.join(__dirname,'../dev/img/battle/keeper-skills/'+skill.id+'-1.webp'))?'img/battle/keeper-skills/':'img/battle/';
    assert.equal(images.length,5);
    if(skill.id==='wound')assert.deepEqual([...info.split('aria-label="턴 피해">')[1].matchAll(/<td>×([.0-9]+)<\/td>/g)].map(m=>+m[1]),skill.ticks);
    images.forEach((src,i)=>{
      assert.equal(src,folder+skill.id+'-'+(i+1)+'.webp');
      assert(fs.existsSync(path.join(__dirname,'../dev',src)));
    });
  }
}
// 전투와 상점은 각자 순서를 섞고 하단 탭을 벗어났다가 돌아오면 듣던 곡을 이어 간다.
{
  const music=html.slice(html.indexOf('const MUSIC_LUFS='),html.indexOf('function unlockMusic('));
  const hashes=JSON.parse(html.match(/const ASSET_HASH=(\{.*?\});/)[1]);
  const players=[];
  class Audio {
    constructor(){this.paused=true;this.starts=0;players.push(this);}
    addEventListener(type,fn){this['on'+type]=fn;}
    play(){assert(players.every(p=>p.paused));this.starts++;this.paused=false;this.onplaying();return Promise.resolve();}
    pause(){this.paused=true;}
  }
  const battleView={},document={hidden:false};
  let randomDraws=0;
  const musicMath=Object.create(Math);
  musicMath.random=()=>{randomDraws++;return Math.random();};
  const sync=new Function('ASSET_HASH','Audio','battleView','document','Math',`
    const asset=p=>p,window={},settingsKey='',ownsSession=true,starting=false,minigameOpen=()=>battleView.minigame;
    const $=selector=>selector==='#layer [data-casino]'&&battleView.casino;
    let tab='inn';
    ${music}
    return (volume=35,nextTab='battle',gesture=true)=>{tab=nextTab;musicVolume=volume;syncMusic(gesture);};
  `)(hashes,Audio,battleView,document,musicMath);
  sync(35,'inn');
  const inn=players[0],original=inn.src;
  assert.ok(!inn.paused&&original.startsWith('audio/inn-theme'));
  sync(35,'battle',false); // 전투 화면이 아직 로딩 중인 시점
  const fight=players[1];
  assert.ok(inn.paused&&!fight.paused);
  const first=fight.src;
  for(const [page,phase] of [['home','ready'],['prep','ready'],['list','ready'],['fight','player'],
      ['fight','casting'],['fight','enemy'],['fight','won'],['fight','choice'],['fight','lost'],['home','done']]){
    battleView.scene={page,b:{phase}};
    sync();
    assert.ok(inn.paused&&!fight.paused);
    assert.equal(fight.src,first);
    assert.equal(fight.starts,1);
  }
  function checkCycles(tab,player,count){
    const songs=Array.from({length:count},(_,i)=>'audio/'+tab+'-'+(i+1)+'.m4a');
    for(const file of songs)assert.ok(hashes[file]&&fs.existsSync(path.join(__dirname,'../dev',file)));
    let previous;
    for(let lap=0;lap<12;lap++){
      const pending=new Set(songs),before=randomDraws;
      for(let i=0;i<count;i++){
        const song=player.src;
        assert.notEqual(song,previous);
        assert.ok(pending.delete(song));
        previous=song;
        sync(0,tab);assert.ok(players.every(p=>p.paused));
        sync(70,'inn');assert.ok(!inn.paused&&player.paused&&inn.src===original);
        sync(70,tab);assert.equal(player.src,song);assert.equal(player.volume,.7);
        player.pause();player.onended();
      }
      assert.equal(pending.size,0);
      assert.ok(randomDraws>before);
    }
    document.hidden=true;sync(35,tab);assert.ok(players.every(p=>p.paused));
    document.hidden=false;sync(35,tab);assert.ok(!player.paused);
  }
  checkCycles('battle',fight,9);
  // 미니게임을 여는 동안에는 여관 음악 대신 전투 음악이 나오고, 나가면 듣던 여관 곡으로 돌아온다.
  sync(35,'inn');
  battleView.minigame=true;sync(35,'inn',false);
  assert.ok(inn.paused&&!fight.paused,'미니게임 동안에는 전투 음악이 나와야 한다');
  const song=fight.src;
  sync(35,'inn',false);assert.equal(fight.src,song);
  battleView.minigame=false;sync(35,'inn',false);
  assert.ok(!inn.paused&&fight.paused&&inn.src===original);
  const battleSong=fight.src;
  sync(35,'shop',false);
  const shop=players[2],shopSong=shop.src;
  assert.ok(inn.paused&&fight.paused&&!shop.paused);
  // 상점에서 다시 그리거나 창을 열어도 재시작하지 않는다.
  for(let i=0;i<6;i++)sync(35,'shop');
  assert.equal(shop.starts,1);
  assert.equal(shop.src,shopSong);
  checkCycles('shop',shop,3);
  const returning=shop.src;
  sync(35,'battle',false);
  assert.ok(inn.paused&&!fight.paused&&shop.paused&&fight.src===battleSong);
  for(const tab of ['bag','guide','inn']){
    sync(35,'shop',false);
    assert.ok(inn.paused&&fight.paused&&!shop.paused&&shop.src===returning);
    sync(35,tab,false);
    assert.ok(!inn.paused&&fight.paused&&shop.paused&&inn.src===original);
  }
  assert.equal(players.length,3);
  // 카지노는 미니게임의 전투 곡을 덮어쓴다. 입구에 들렀다 나와도 목록과 재생 위치를 지킨다.
  const levels=[-18.1,-15,-16,-11.1,-10];
  const tracks=levels.map((_,i)=>'audio/casino/track-'+(i+1)+'.mp3');
  for(const file of tracks)assert.ok(hashes[file]&&fs.existsSync(path.join(__dirname,'../dev',file)));
  function casino(on,volume=35){
    battleView.casino=battleView.minigame=on;
    sync(volume,'inn',false);
  }
  casino(true);
  const room=players[3];
  let previous;
  for(let lap=0;lap<12;lap++){
    const pending=new Set(tracks),before=randomDraws;
    for(let i=0;i<tracks.length;i++){
      const song=room.src,starts=room.starts;
      assert.ok(!room.paused&&inn.paused&&shop.paused&&fight.paused);
      assert.ok(pending.delete(song));
      assert.notEqual(song,previous);
      assert.ok(Math.abs(room.volume-.35*10**((-22.5-levels[tracks.indexOf(song)])/20))<1e-8);
      casino(true);assert.equal(room.starts,starts);
      casino(true,0);assert.ok(players.every(p=>p.paused));
      casino(false);assert.ok(!inn.paused&&room.paused&&inn.src===original);
      casino(true);assert.equal(room.src,song);
      previous=song;
      room.pause();room.onended();
    }
    assert.ok(randomDraws>before);
  }
  document.hidden=true;casino(true);assert.ok(players.every(p=>p.paused));
  document.hidden=false;casino(true);assert.ok(!room.paused);
  casino(false);
  assert.ok(!inn.paused&&room.paused&&players.length===4);
}
// 이어하기는 정지 그림만 표시하고, 새로 얼거나 풀리는 칸만 한 번씩 움직인다.
{
  const start=html.indexOf('    syncIce(){');
  assert(start>0);
  const method=html.slice(start,html.indexOf('    paintBoard(pop=',start));
  const scene=new Function('return new class { '+method+' }')();
  const played=[],frozen=[1,6];
  scene.b={effects:{frozen}};
  scene.motion=true;
  scene.textures={exists:()=>true};
  scene.iceOverlay=i=>({
    active:true,
    destroy(){this.active=false;},
    once(event,fn){assert.equal(event,'animationcomplete');this.done=fn;return this;},
    play(key){played.push([i,key]);this.done?.();}
  });
  scene.syncIce();
  assert.deepEqual([...scene.iceCells.keys()],[1,6]);
  assert.deepEqual(played,[]);
  frozen.push(25);
  scene.syncIce();scene.syncIce();
  assert.deepEqual(played.splice(0),[[25,'freezeCell']]);
  scene.b.effects=null;
  scene.syncIce();scene.syncIce();
  assert.equal(scene.iceCells.size,0);
  assert.deepEqual(played.splice(0),frozen.map(i=>[i,'thawCell']));
  // 변신 중엔 서리 드래곤과 같은 시계로 그린다. 다음 빙결부터 새 칸만 따로 움직인다.
  scene.current={rise:{}};
  scene.b.effects={frozen:[1,6]};
  scene.syncIce();
  assert.equal(scene.iceCells.size,2);
  assert.deepEqual(played,[]);
  scene.current=null;
  scene.b.effects.frozen.push(25);
  scene.syncIce();
  assert.deepEqual(played.splice(0),[[25,'freezeCell']]);
  scene.motion=false;
  scene.b.effects=null;
  scene.syncIce();
  scene.b.effects={frozen};
  scene.syncIce();
  assert.equal(scene.iceCells.size,3);
  assert.deepEqual(played,[]);
}
// 연출은 행동 결과만 읽는다. 레벨별 그림과 1초 안에 끝나는지 따로 확인한다.
{
  const vfx=html.slice(html.indexOf('function btClip('),html.indexOf('function btScene('));
  const {btClip,btEffects}=new Function('BATTLE_SKILL',vfx+'\nreturn {btClip,btEffects}')(new Set(skills.map(s=>s.id)));
  const dir=path.join(__dirname,'../dev/img/battle/vfx');
  const {foes,clips}=JSON.parse(fs.readFileSync(path.join(dir,'frames.json'),'utf8'));
  const keeperDir=path.join(dir,'../keeper-skills');
  const keeperClips=JSON.parse(fs.readFileSync(path.join(keeperDir,'frames.json')));
  Object.assign(clips,keeperClips);
  const eArt=JSON.parse(fs.readFileSync(path.join(dir,'../enemies-e.json'),'utf8'));
  assert.equal(foes.length,44);
  assert.equal(eArt.length,53);
  // 변신 전후의 실제 키·발밑·중앙은 같고 원본 비율을 유지한다.
  const [l,t,r,b]=eArt[51].box,[left,top,right,bottom]=eArt[52].box;
  const {zoom,originX,originY}=sim.frostFit(eArt[51].box,eArt[52].box);
  const x=n=>128+(n-256*originX)*zoom,y=n=>256+(n-256*originY)*zoom;
  assert(Math.abs(x((left+right)/2)-(l+r)/2)<1e-6);
  assert(Math.abs(y(bottom)-b)<1e-6&&Math.abs(y(top)-t)<1e-6);
  assert(Math.abs(x(right)-x(left)-(r-l))<1);
  assert(x(left)>=0&&x(right)<=256&&y(top)>=0&&y(bottom)<=256);
  assert.equal(foes.length+eArt.length,new Set(sim.BATTLE_ENEMY_FRAME.values()).size);
  for(const {box:[l,t,r,b],hit:[x,y,w,h]} of eArt){
    assert(l>=0&&t>=0&&l<=x&&x<r&&t<=y&&y<b&&r<=256&&b<=240);
    assert.equal(w,r-l);assert.equal(h,b-t);
  }
  const seen=new Set();
  function check(enemy,action,shield,keys){
    const {clips:plan,hits}=btEffects(enemy,action,shield);
    assert.deepEqual(plan.map(c=>c.key),keys);
    assert(hits.every(t=>t>0&&t<1000));
    for(const {key,start,duration} of plan){
      assert(start>=0&&duration>0&&start+duration<1000);
      assert(clips[key]>2&&fs.existsSync(path.join(key in keeperClips?keeperDir:dir,key+'.webp')));
      seen.add(key);
    }
    return hits;
  }
  for(const id of ['sword','axe','bow','shield','helm','armor',...skills.map(s=>s.id)]){
    const skill=skills.find(s=>s.id===id);
    const type=skill?.type??(['shield','helm','armor'].includes(id)?'방어':'공격');
    const tiers=skill?['base','base','enhanced','enhanced','ultimate']:
      ['base','base','enhanced','enhanced','high','ultimate','ultimate'];
    tiers.forEach((tier,i)=>{
      const key=id+'_'+tier,action={id,type,level:i+1};
      assert.equal(btClip(id,i+1),key);
      if(skill){
        const frames=key in keeperClips?{base:16,enhanced:20,ultimate:24}[tier]:type!=='공격'?40:id==='triple'?38:id==='smash'?34:26;
        assert.equal(clips[key],frames,key);
      }
      const n=type==='공격'?skill?.hits||1:0;
      assert.equal(check(false,action,0,[key]).length,n);
      if(type!=='버프')assert.equal(check(false,{...action,echo:2},0,[key,key]).length,2*n);
    });
  }
  check(true,{blocked:0,hit:3},0,['enemy_hit_base']);
  check(true,{blocked:3,hit:0},7,['block_base']);
  check(true,{blocked:3,hit:0},3,['block_base','shield_break_base']);
  check(true,{blocked:2,hit:1},2,['block_base','shield_break_base','enemy_hit_base']);
  for(const key of ['thorns_hit_base','wound_tick_base']){
    assert.equal(keeperClips[key],16);assert(fs.existsSync(path.join(keeperDir,key+'.webp')));seen.add(key);
  }
  assert.equal(seen.size,122);
  assert.deepEqual([...seen].sort(),Object.keys(clips).sort());
}
const tile=(id='sword',level=1)=>({id,level});
const reload=s=>sim.parseSave(JSON.stringify(s));
// 5단계 전투가 시작된 시점에 딱 한 번 기록한다. 다른 적, 준비, 이어하기, 재도전은 제외한다.
{
  const s=sim.newState(),b=s.battle;
  s.inn=6;s.battleGuideDone=true;
  const i=sites.findIndex(place=>place.dragon);
  assert.equal(sites[i].id,'first-commission');
  b.site=sites[i-1].id;b.stage=5;
  assert.equal(sim.dragonIntroDue(s),false);
  b.site=sites[i].id;b.stage=4;
  assert.equal(sim.dragonIntroDue(s),false);
  b.stage=5;b.hp=10;b.cleared=Object.fromEntries(sites.slice(0,i).map(place=>[place.id,5]));b.cleared[b.site]=4;
  delete s.dragonIntroSeen;
  assert(sim.battlePrepare(s));
  assert.equal(sim.dragonIntroDue(reload(s)),true);
  assert.equal(sim.dragonIntroDue({...s,practice:true}),false);
  assert(sim.battleStart(s));
  assert.equal(s.dragonIntroSeen,true);
  assert.equal(sim.dragonIntroDue(reload(s)),false);
  const old=structuredClone(s);delete old.dragonIntroSeen;
  assert.equal(reload(old).dragonIntroSeen,true);
  assert(sim.battleLose(b,true));
  const again=reload(s);
  assert.equal(again.dragonIntroSeen,true);
  again.battle.stage=5;
  assert(sim.battlePrepare(again));
  assert.equal(sim.dragonIntroDue(again),false);
  assert.equal(sim.newState().dragonIntroSeen,false);
}
// 편성 버튼은 아직 동료를 데려간 적 없는 저장에만 한 번 비춘다.
{
  const s=sim.newState();
  assert.equal(s.crewSpotSeen,false);
  delete s.crewSpotSeen;
  assert.equal(reload(s).crewSpotSeen,false);
  s.crewSpotSeen=true;
  assert.equal(reload(s).crewSpotSeen,true);
}
function fresh(learned=[]){
  const s=sim.newState();
  s.inn=6;s.welcomeLevels=[2,3,5]; // 불러올 때 이미 수령한 웰컴 보상을 전투 보상으로 세지 않는다.
  s.keeper=sim.keeperFrom({lv:15,hpUps:'12121212121212',hp:1});
  // 배운 스킬은 모험지 보스를 이기고 다음 모험지로 넘어갈 때 하나씩 생긴다.
  if(learned.length){
    s.battle.site=sites[learned.length].id;
    s.battle.cleared=Object.fromEntries(sites.slice(0,learned.length).map(site=>[site.id,5]));
    s.battle.skills=learned;
  }
  assert(sim.battleStart(s));
  assert.equal(s.battle.hp,sim.keeperStats(s.keeper).hp);
  return s;
}
function prepare(s,...spells){
  const b=s.battle;
  spells.forEach((m,i)=>{b.board[i]=m;assert(sim.battleQueue(b,i));});
  assert(sim.battlePass(b));
}
function use(s,id,level=1){prepare(s,tile(id,level));return sim.battleUse(s);}
{
  const old=sim.newState();
  delete old.battle;
  const s=reload(old),b=s.battle;
  assert.equal(b.mana,30);
  s.inn=5;assert(!sim.battleStart(s));
  s.inn=6;assert(sim.battleStart(s));
  assert(!sim.battleStart(s));
  const start=Date.now();
  assert(sim.battleSummon(b,start));assert.equal(b.mana,29);
  assert.equal(b.board.filter(Boolean).length,1);
  assert.deepEqual(reload(s).battle,b);
  sim.battleRecover(b,start+299999);assert.equal(b.mana,29);
  sim.battleRecover(b,start+300000);assert.equal(b.mana,30);
  b.mana=1;assert(sim.battleSummon(b,start+300001));
  assert(!sim.battleSummon(b));
  assert.equal(sim.restoreBattle(structuredClone(b),start+1200001).mana,3);
  s.innTickets=0;assert(!sim.battleRecharge(s));assert.equal(b.mana,0);
  s.innTickets=1;assert(sim.battleRecharge(s));assert.equal(s.innTickets,0);assert.equal(b.mana,30);
  s.innTickets=2;
  assert(!sim.battleRecharge(s));assert.equal(s.innTickets,2);
  assert(sim.battlePass(b));assert.equal(reload(s).battle.phase,'enemy');
  sim.battleMonsterTurn(b);
  assert.equal(b.mana,35);assert(!sim.battleRecharge(s));assert.equal(s.innTickets,2);
  sim.battleRecover(b,start+36000000);assert.equal(b.mana,35);
  assert.equal(sim.battleMonsterTurn(b),false);
  b.board.fill(tile());assert(!sim.battleSummon(b));assert.equal(b.mana,35);
  assert(sim.battleMove(b,0,1));assert.deepEqual(b.board[1],tile('sword',2));
  assert(sim.battleMove(b,2,1));assert.deepEqual(b.board.slice(1,3),[tile(),tile('sword',2)]);
  assert(sim.battleMove(b,2,0));assert.equal(b.board[2],null);
  assert(sim.battleMove(b,0,'trash'));assert.equal(b.mana,35);
  for(const [id,level] of [['sword',7],['helm',7],['punch',5]]){
    b.board[0]=tile(id,level);b.board[1]=tile(id,level);
    assert(sim.battleMove(b,0,1));assert(!sim.battleMove(b,0,-1));
    assert.deepEqual(b.board.slice(0,2),[tile(id,level),tile(id,level)]);
    b.board[1]=tile('axe',level);assert(sim.battleMove(b,0,1));
    assert.deepEqual(b.board.slice(0,2),[tile('axe',level),tile(id,level)]);
  }
  b.board.fill(null);
  for(const corrupt of [{board:[]},{cleared:1},{stage:6},{skills:['abc']},{offer:'abc'},{mana:-1},{foe:null}]){
    assert(!sim.battleValid({...b,...corrupt}));
  }
}
{
  const s=fresh(['rest','punch']),b=s.battle;
  b.queue=[tile('axe',3)];b.turnSummons=6;
  const spells=[tile('sword',3),tile('punch',4),tile('sword',4),tile('bow',5),tile('shield',2),
    tile(),tile('axe',1),tile('sword',3),tile('rest',2),tile('shield',3)];
  spells.forEach((m,i)=>{b.board[i*7+6]=m;});
  const expected=structuredClone(b);
  expected.board=[tile('sword',4),tile('sword',3),tile('sword',3),tile(),tile('axe',1),tile('bow',5),tile('shield',3),
    tile('shield',2),tile('rest',2),tile('punch',4),...Array(60).fill(null)];
  assert(sim.battleSort(b));assert.deepEqual(b,expected);
  assert.deepEqual(reload(s).battle,expected);
  b.phase='enemy';assert(!sim.battleSort(b));
}
{
  const s=fresh(),b=s.battle,start=Date.now();
  b.mana=10;b.regenAt=start;s.innTickets=2;
  assert.equal(reload(s).battle.mana,10);
  b.mana=29;
  assert(sim.battleRecharge(s,start));assert.equal(b.mana,30);assert.equal(s.innTickets,1);
  assert(sim.battleSummon(b,start));assert.equal(b.mana,29);
  assert(!sim.battleRecharge(s,start+300000));assert.equal(b.mana,30);assert.equal(s.innTickets,1);
}
// 소환은 성공한 것만 센다. 충전·삭제·저장 복원은 새 턴이 아니다.
{
  const old=fresh(),now=Date.now();
  delete old.battle.turnSummons;
  const s=reload(old),b=s.battle;
  assert.equal(b.turnSummons,0);
  b.board.fill(tile());assert(!sim.battleSummon(b,now));assert.equal(b.turnSummons,0);
  b.board.fill(null);s.innTickets=2;
  for(let i=0;i<20;i++)assert(sim.battleSummon(b,now));
  assert(!sim.battleSummon(b,now));
  assert.deepEqual([b.turnSummons,b.mana],[20,10]);
  const legacy=structuredClone(s);
  legacy.battle.turnSummons=40;
  assert.deepEqual(reload(legacy).battle,b);
  assert(!sim.battleValid({...b,turnSummons:41}));
  assert(sim.battleMove(b,b.board.findIndex(Boolean),'trash'));
  const next=reload(s),saved=next.battle;
  const before=structuredClone(saved);
  assert(!sim.battleSummon(saved,now));assert.deepEqual(saved,before);
  assert(sim.battleRecharge(next,now));assert(!sim.battleSummon(saved,now));
  assert.deepEqual([saved.turnSummons,saved.mana],[20,30]);
  assert(sim.battlePass(saved));assert(sim.battleMonsterTurn(saved,now));
  assert.deepEqual([saved.turnSummons,saved.mana],[0,35]);
  assert(sim.battleSummon(saved,now));assert.equal(saved.turnSummons,1);
}
// 3칸을 모두 채워도 턴 넘기기 전에는 어떤 효과도 적용하지 않는다.
{
  const s=fresh(['punch']),b=s.battle,hp=b.foe.hp;
  const ordered=[tile('sword',3),tile('shield',2),tile('punch',4)];
  b.board.fill(tile('axe'));
  const slots=[35,1,69],queued=ordered.map((m,i)=>({...m,from:slots[i]}));
  for(const [n,i] of slots.entries()){
    b.board[i]=ordered[n];assert(sim.battleQueue(b,i));assert.equal(b.board[i],null);
    assert(!sim.battleQueue(b,i));assert(sim.battleSummon(b));assert(b.board[i]);
  }
  assert.deepEqual(b.queue,queued);assert(!sim.battleQueue(b,0));assert(!sim.battleUse(s));
  assert.deepEqual([b.phase,b.used,b.shield,b.foe.hp],['player',0,0,hp]);
  const t=reload(s);
  assert.deepEqual(t.battle.queue,queued);assert(sim.battlePass(t.battle));assert(!sim.battlePass(t.battle));
  assert.equal(sim.battleUnqueue(t.battle,0),-1);assert.deepEqual(t.battle.queue,ordered);
  assert(!sim.battleSummon(t.battle));assert(!sim.battleQueue(t.battle,0));assert(!sim.battleMove(t.battle,0,'trash'));
  const first=sim.battleUse(t);
  assert.equal(first.id,'sword');assert.equal(t.battle.foe.hp,hp-first.amount);assert.equal(t.battle.shield,0);
  const resumed=reload(t),r=resumed.battle;
  assert.deepEqual(r.queue,ordered.slice(1));
  const second=sim.battleUse(resumed);assert.equal(second.id,'shield');assert.equal(r.shield,second.amount);
  const third=sim.battleUse(resumed);assert.equal(third.id,'punch');
  assert.equal(r.foe.hp,hp-first.amount-third.amount);assert.equal(r.phase,'enemy');assert(!sim.battleUse(resumed));
  assert(r.board.every(Boolean));assert(sim.battleMonsterTurn(r));assert(!sim.battleMonsterTurn(r));
  assert.equal(r.phase,'player');assert.deepEqual(r.queue,[]);
}
// 대기 취소는 선택한 한 칸만 돌려놓는다. 저장·복원 뒤에도 순서와 원래 위치를 기억한다.
{
  const s=fresh(['punch']),b=s.battle;
  b.turnSummons=6;b.mana=23;
  b.board[0]=tile('sword',2);b.board[33]=tile('punch',4);b.board[68]=tile('sword',2);
  const before=structuredClone(b);
  for(const i of [0,33,68])assert(sim.battleQueue(b,i));
  const resumed=reload(s).battle;
  for(const index of [-1,3,0.5,'0'])assert.equal(sim.battleUnqueue(resumed,index),-1);
  assert.equal(sim.battleUnqueue(resumed,1),33);
  assert.deepEqual(resumed.board[33],tile('punch',4));
  assert.deepEqual(resumed.queue.map(m=>m.from),[0,68]);
  assert.equal(sim.battleUnqueue(resumed,0),0);
  assert.equal(sim.battleUnqueue(resumed,0),68);
  assert.equal(sim.battleUnqueue(resumed,0),-1);
  assert.deepEqual(resumed,before);
}
{
  const s=fresh(),b=s.battle;
  b.board.fill(tile('axe'));b.board[31]=tile('shield',3);b.pendingChests.push('armorChest');
  assert(sim.battleQueue(b,31));
  const full=structuredClone(b);
  assert.equal(sim.battleUnqueue(b,0),-1);assert.deepEqual(b,full);
  b.board[0]=b.board[32]=null;
  assert.equal(sim.battleUnqueue(b,0),32);
  assert.deepEqual(b.board[32],tile('shield',3));assert.deepEqual(b.board[31],full.board[31]);
  b.used=1;b.queue=[tile('bow',2)]; // 이전 판에서 위치 없이 저장된 마법
  const old=reload(s).battle;
  assert.equal(sim.battleUnqueue(old,0),0);assert.deepEqual(old.board[0],tile('bow',2));
  assert.equal(old.used,1);assert(sim.battleQueue(old,0));
  assert(sim.battlePass(old));assert.equal(sim.battleUnqueue(old,0),-1);
}
{
  const s=fresh();delete s.battle.queue;s.battle.used=2;
  const b=reload(s).battle;b.board[1]=tile();b.board[2]=tile('shield');
  assert(sim.battleQueue(b,1));assert(!sim.battleQueue(b,2));assert(b.board[2]);
  assert(sim.battleLose(b));assert.deepEqual(b.queue,[]);
}
for(const full of [false,true]){
  const s=fresh(),b=s.battle,unused=[tile('shield',2),tile('axe',4)];
  prepare(s,tile('sword',7),...unused);
  if(full)b.board.fill(tile());
  sim.battleUse(s);
  assert.equal(b.phase,'won');assert(!sim.battleUse(s));assert(!sim.battleMonsterTurn(b));
  const next=reload(s);assert(sim.battleProceed(next));
  const resumed=reload(next);
  assert.equal(resumed.battle.phase,'ready');
  assert.deepEqual(resumed.battle,next.battle);
  assert(sim.battleStart(resumed));
  assert.deepEqual(full?resumed.battle.queue:resumed.battle.board.filter(Boolean),unused);
}
// 전투는 여관 운영 8시간 제한과 별개다. 장기 미접속으로 마력 외에는 진행되지 않는다.
{
  const s=fresh(),b=s.battle;
  Object.assign(b,{site:sites[2].id,stage:3,cleared:{[sites[2].id]:2},hp:26,
    foe:{name:'말랑 슬라임',hp:300},skills:['punch','focus'],mana:3,regenAt:Date.now()-365*86400000});
  b.board[31]=tile('punch',3);b.board[56]=tile('axe',2);
  b.board[1]=tile('shield',3);b.board[2]=tile('focus',2);
  for(const i of [1,2,56])assert(sim.battleQueue(b,i));
  assert(sim.battlePass(b));sim.battleUse(s);sim.battleUse(s);
  assert.equal(b.phase,'casting');
  const restored=reload(s);
  assert.deepEqual(restored.battle,{...b,mana:30,regenAt:restored.battle.regenAt});
  const result=sim.battleUse(restored);
  assert.deepEqual([result.amount,result.echo,restored.battle.phase],[35,24,'enemy']);
  const next=reload(restored);
  assert.equal(sim.battleMonsterTurn(next.battle).hit,0);
  next.battle.regenAt=Date.now()-30*86400000;
  assert.equal(reload(next).battle.mana,35);
}
{
  const s=fresh(),b=s.battle,hp=b.hp;
  prepare(s,tile('axe',2),tile('shield',3),tile('armor',2));
  assert.equal(sim.battleUse(s).amount,35);
  sim.battleUse(s);sim.battleUse(s);
  assert.equal(b.phase,'enemy');assert.equal(b.shield,9);
  assert(!sim.battleUse(s));assert(!sim.battleSummon(b));assert(!sim.battlePass(b));
  const action=sim.battleMonsterTurn(b);
  assert.equal(action.blocked,3);assert.equal(action.hit,0);assert.equal(b.hp,hp);
  assert.equal(b.shield,0);assert.equal(b.used,0);assert.equal(b.mana,35);
  use(s,'helm',1);sim.battleMonsterTurn(b);
  assert.equal(b.hp,hp-2);
  b.hp=1;sim.battlePass(b);sim.battleMonsterTurn(b);
  assert.equal(b.phase,'lost');assert.equal(b.stage,1);assert.equal(b.board.filter(Boolean).length,0);
}
{
  // 보호막 막대가 가득 차도 실제 보호막은 계속 쌓이고, 적 차례를 불러와도 한 번만 막는다.
  const s=fresh(),b=s.battle,max=b.hp;
  b.hp=max-5;
  prepare(s,tile('shield',7),tile('helm',7),tile('armor',7));
  for(let n=1;n<=3;n++){
    sim.battleUse(s);
    assert.equal(b.shield,n*max);
    assert.equal(b.hp,max-5);
  }
  const restored=reload(s).battle;
  assert.equal(restored.shield,3*max);
  assert.equal(sim.battleMonsterTurn(restored).blocked,3);
  assert.deepEqual([restored.shield,restored.hp],[0,max-5]);
  sim.battlePass(restored);
  assert.equal(sim.battleMonsterTurn(restored).hit,3);
}
{
  const s=fresh(),b=s.battle;
  b.skills=['doping','focus','triple'];
  prepare(s,tile('doping',5),tile('doping'),tile('focus'));
  sim.battleUse(s);sim.battleUse(s);assert.equal(b.doping,40);
  sim.battleUse(s);sim.battleMonsterTurn(b);
  assert.deepEqual(reload(s).battle,b);
  prepare(s,tile('triple'),tile('focus',5),tile('shield',3));
  const hit=sim.battleUse(s);
  assert.deepEqual([hit.hits,hit.amount,hit.echo],[3,117,69]);
  assert.equal(b.focus+b.doping,0);
  sim.battleUse(s);sim.battleUse(s);assert.equal(b.shield,12);
  b.skills=['lunch'];sim.battleMonsterTurn(b);use(s,'lunch',5);
  assert.equal(b.hp,sim.keeperStats(s.keeper).hp);
}
{
  assert.equal(skills.length,31);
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
  assert(sim.battleChoose(b,true,'punch'));assert.deepEqual(b.board[3],tile('punch',4));
  assert(!b.skills.includes('punch'));
  for(const owned of [[],['rest','focus']]){
    b.phase='player';b.skills=owned;const tally=[0,0,0];b.board.fill(null);
    for(let i=0;i<10000;i++){
      b.mana=25;b.turnSummons=0;assert(sim.battleSummon(b));
      const m=b.board.find(Boolean);assert.equal(m.level,1);
      tally[['sword','axe','bow'].includes(m.id)?0:owned.includes(m.id)?2:1]++;
      b.board.fill(null);
    }
    const expected=owned.length?[4000,3000,3000]:[5500,4500,0];
    for(let i=0;i<3;i++)assert(Math.abs(tally[i]-expected[i])<180);
  }
}
// 2-1 최초 클리어 보상만 남고, 2-2 패배·포기와 2-1 재클리어에서는 지급하지 않는다.
for(const forfeit of [false,true])for(const left of [5,40]){
  const s=fresh(),b=s.battle;
  b.site=sites[1].id;b.cleared={[sites[0].id]:5};b.phase='ready';b.foe=null;
  assert(sim.battleStart(s));
  const balance=s=>[s.gold,s.keeper.exp,JSON.stringify(s.guestWorld.items),JSON.stringify(s.battle.cleared)];
  const before=balance(s);
  use(s,'sword',7);
  assert.equal(b.phase,'won');assert.ok(b.reward.items.length);
  const earned=balance(s);
  assert.notEqual(earned[2],before[2]);
  assert(sim.battleProceed(s));assert(sim.battleStart(s));
  b.mana=left;b.turnSummons=20;
  b.regenAt=Date.now();
  s.innTickets=3;
  if(forfeit)assert(sim.battleLose(b,true));
  else{
    b.hp=1;
    assert(sim.battlePass(b));assert(sim.battleMonsterTurn(b));
  }
  assert.deepEqual([b.phase,b.site,b.stage,b.reward],['lost',sites[1].id,1,null]);
  assert.deepEqual(balance(s),earned);
  let retry=reload(s);
  assert.deepEqual(balance(retry),earned);
  assert(!sim.battleStart(retry));
  const now=Date.now()+1000;
  assert(sim.battlePrepare(retry,now));
  assert.deepEqual([retry.battle.mana,retry.battle.regenAt,retry.innTickets],[30,now,3]);
  assert(sim.battlePrepare(retry,now+1000));assert.equal(retry.battle.regenAt,now);
  assert.deepEqual([retry.battle.phase,retry.battle.site,retry.battle.stage],['ready',sites[1].id,1]);
  const foe=retry.battle.foe;
  assert.ok(foe?.hp>0);
  retry=reload(retry);
  assert(sim.battleStart(retry));
  assert.deepEqual(retry.battle.foe,foe);
  assert.equal(retry.battle.hp,sim.keeperStats(retry.keeper).hp);
  assert.equal(retry.battle.mana,30);
  assert.equal(retry.battle.turnSummons,0);
  assert(sim.battleSummon(retry.battle,now+5000));
  assert.equal(reload(retry).battle.mana,29);
  sim.battleRecover(retry.battle,now+5000+299999);assert.equal(retry.battle.mana,29);
  sim.battleRecover(retry.battle,now+5000+300000);assert.equal(retry.battle.mana,30);
  use(retry,'sword',7);
  assert.deepEqual(retry.battle.reward,{gold:0,items:[],exp:0,mana:10});
  assert.equal(retry.battle.mana,40);
  assert.deepEqual(balance(retry),earned);
}
{
  const s=fresh(),b=s.battle,hp=b.hp;
  b.hp=10;b.board[1]=tile('bow',3);
  use(s,'sword',7);
  assert.equal(b.hp,10+Math.floor(hp/5));
  assert.equal(b.phase,'won');assert.equal(b.used,0);
  assert.equal(b.mana,40);
  assert.deepEqual(reload(s).battle,b);
  const legacy=structuredClone(s);
  delete legacy.battle.reward.mana;legacy.battle.mana=25;
  assert.deepEqual(reload(reload(legacy)).battle,{...b,mana:35});
  const before=[s.gold,s.keeper.exp,JSON.stringify(s.guestWorld.items)];
  assert(sim.battleProceed(s));assert.equal(b.mana,40);assert.deepEqual(b.board[1],tile('bow',3));
  assert(!sim.battleProceed(s));assert(!sim.battleLose(b));
  assert.equal(b.phase,'ready');assert(sim.battleStart(s));assert(sim.battleLose(b));
  assert(sim.battlePrepare(s));assert(sim.battleStart(s));
  use(s,'sword',7);
  assert.deepEqual([s.gold,s.keeper.exp,JSON.stringify(s.guestWorld.items)],before);
  assert.equal(b.reward.gold,0);
  // 운: 최대 100, 재료 +1은 운 1당 0.5%(운 100에서 50%).
  const x=fresh(),rng=math.random;
  for(const [luck,limit] of [[100,.5],[150,.5],[99,.495],[1,.005]]){
    sim.keeperBonuses.set(x.keeper,{hp:0,atk:0,luck});
    assert.equal(sim.keeperStats(x.keeper).luck,Math.min(100,luck));
    for(const roll of [limit-.0001,limit]){
      math.random=()=>roll;
      x.battle.cleared={};x.battle.phase='player';x.battle.foe.hp=1;
      const hit=use(x,'sword');
      assert.equal(!!hit.extraMaterial,roll<limit,luck+' '+roll);
      assert.equal(x.battle.reward.items.length,roll<limit?2:1);
      x.battle.phase='player';x.battle.foe.hp=1;
      assert.ok(!use(x,'sword').extraMaterial);
      assert.equal(x.battle.reward.items.length,0);
    }
  }
  math.random=rng;
}
{
  assert.equal(sites.length,63);
  assert.equal(new Set(sites.map(site=>site.id)).size,63);
  assert.equal(sites[3].id,'see-off-adventurers');assert.equal(sites[3].elite,'너구리 막내');
  assert.equal(sites[14].elite,'너구리 삼형제');
  assert.equal(sites[17].id,'drive-wolves-from-gate');
  const frames=sim.BATTLE_ENEMY_FRAME;
  const overview=JSON.parse(fs.readFileSync(path.join(__dirname,'../dev/img/battle/overview.json'),'utf8'));
  for(const site of sites){
    const card=overview.frames[site.artId||site.id]?.frame;
    assert(card&&card.w===824&&card.h===134,site.id);
  }
  assert.equal(frames.size,97);
  const eNames=new Set(sites.filter(site=>site.rank==='E').flatMap(site=>
    [1,4,5].flatMap(stage=>sim.battleMonster(site,stage).names)));
  assert.equal(eNames.size,52);
  // 원본 시트 순서를 고정해 모험지 표가 바뀌어도 잘못된 외형이 나오는 것을 잡는다.
  const sprites=[
    '뿔토끼','꼬마 오크','해골 병사','가시 덩굴','동굴 거미',
    '떠돌이 들개','오크 졸병','떠도는 도깨비불','도마뱀 병사','숲 망령',
    '전리품 훔치는 고블린','길목 막는 코볼트','저절로 움직이는 단검','바위인 척하는 거북','모집지 찢는 임프',
    '갈라지는 슬라임','덫 망가뜨리는 족제비','고블린 궁수','뒤쫓는 박쥐','의뢰서 먹는 종이벌레',
    '무기 줍는 고블린','망보는 어린 늑대','불 끄는 박쥐 떼','짐 나르는 꼬마 골렘','짐 노리는 오크 도적',
    '냄새 맡은 하이에나','길 바꾸는 장난 유령','불빛 따라온 큰 나방','생각보다 큰 슬라임','목소리 흉내 내는 메아리새',
    '드래곤을 섬기는 코볼트','보물 상자 미믹','굶주린 오크','주인 잃은 대검','알 지키는 큰 도마뱀',
    '시비 거는 오크 싸움꾼','웅덩이 대왕 슬라임','덫에 걸린 회색 늑대','살아난 훈련용 허수아비','길목 노리는 고블린 도적',
    '게시판에 깃든 유령','들판을 떠도는 해골 창병','검은 갈기 우두머리 늑대','천장에 숨은 큰 거미','창고지기 골렘',
    '고갯길 지키는 오크 대장','몰래 먹으러 온 구울','길 잃은 새끼 미노타우로스','모닥불을 삼키는 그림자','한 몸이 된 슬라임 무리',
    '길을 지우는 안개 정령','잠에서 깬 새끼 드래곤','새끼 서리 드래곤'
  ];
  assert.deepEqual(new Set(sprites.slice(0,-1)),eNames);
  sprites.forEach((name,i)=>assert.equal(frames.get(name),44+i,name));
  const dragon={site:'first-commission',stage:5,phase:'player',foe:{name:sprites[51]}};
  assert.equal(sim.battleFoeName(dragon),sprites[51]);
  dragon.effects={frost:true};
  assert.equal(sim.battleFoeName(dragon),sprites[52]);
  delete dragon.effects;dragon.phase='won';
  assert.equal(sim.battleFoeName(dragon),sprites[52]);
  assert.equal(dragon.foe.name,sprites[51]);
  assert.equal(sim.battleFoeName({...dragon,stage:4,foe:{name:sprites[30]}}),sprites[30]);
  const names=sites.slice(0,18).flatMap(site=>sim.battleMonster(site,1).names);
  assert.deepEqual([...new Set(names)].map(name=>frames.get(name)),[0,1,2,3,4,5,6,7]);
  assert.equal(frames.get('말랑 슬라임'),0);
  assert.equal(frames.get('텅 빈 녹슨 갑옷'),7);
  assert.equal(frames.get('너구리 삼형제'),22);
  assert.equal(frames.get('늙은 늑대 우두머리'),43);
  let s=fresh();
  const book='recipe-book:일반',draw='costume-gacha-ticket',ticket='inn-ticket';
  const awards=[500,500,500,500,book,1000,1000,1000,1000,draw,1500,1500,1500,draw,2000,2000,2000,ticket];
  const balances=s=>[s.gold,s.stats.earned,s.guestWorld.items[book]||0,s.costume.tickets,s.innTickets];
  let totalBonusGold=0,totalExp=0;
  // 노션 '밸런스 수치' 2·3번 F 표: [스테이지 1~3, 정예, 보스] 경험치와 18곳 [일반, 정예, 보스] 체력·공격력.
  const expTable=[[152,228,380],[154,231,385],[156,234,390],[158,237,395],[160,240,400],[162,243,405],
    [164,246,410],[166,249,415],[168,252,420],[170,255,425],[172,258,430],[174,261,435],
    [176,264,440],[178,267,445],[180,270,450],[182,273,455],[184,276,460],[186,279,465]];
  const statsTable=[
    [280,420,700,3,5,6],[280,420,700,3,5,6],[320,480,800,3,5,7],
    [350,525,875,4,5,7],[370,555,925,4,6,8],[400,600,1000,4,6,8],
    [420,630,1050,4,6,9],[430,645,1075,4,7,9],[440,660,1100,5,7,9],
    [460,690,1150,5,7,10],[470,705,1175,5,8,10],[490,735,1225,5,8,10],
    [500,750,1250,5,8,11],[510,765,1275,6,8,11],[530,795,1325,6,9,11],
    [540,810,1350,6,9,12],[560,840,1400,6,9,12],[570,855,1425,6,9,12]
  ];
  for(const [n,site] of sites.slice(0,18).entries()){
    assert.equal(frames.get(site.elite),8+n);
    assert.equal(frames.get(site.boss),26+n);
    const sum={gold:0,items:0,exp:0};
    for(let stage=1;stage<=5;stage++){
      if(n||stage>1){
        assert.equal(s.battle.phase,'ready');
        assert(sim.battlePrepare(s));
        const {hp,foe,mana}=s.battle;
        assert(!sim.battlePass(s.battle));assert(!sim.battleSummon(s.battle));
        s=reload(s);
        assert(sim.battlePrepare(s));assert(sim.battleStart(s));
        assert.deepEqual(s.battle.foe,foe);assert.equal(s.battle.mana,mana);
        if(stage>1)assert.equal(s.battle.hp,hp);
      }
      const b=s.battle,monster=sim.battleMonster(site,stage),mana=b.mana;
      assert.equal(b.site,site.id);assert.equal(b.stage,stage);
      const column=Math.max(0,stage-3);
      assert.equal(b.foe.hp,statsTable[n][column]);
      assert.equal(sim.battlePrize(b).exp,expTable[n][column]);
      assert.equal(monster.attack,statsTable[n][column+3]);
      assert.equal(monster.slots,n<2||stage<4?0:n>=10&&stage===5?2:1);
      const first=sim.battlePrize(b),before=balances(s);
      const award=stage===5?awards[n]:null;
      const extra=typeof award==='number'?award:0;
      const bonus=extra?{id:'gold',amount:extra}:award?{id:award,amount:1}:null;
      assert.deepEqual(first.bonus??null,bonus);
      b.turnSummons=6;b.board[5]=tile('axe');use(s,'sword',7);assert.equal(b.phase,'won');
      const gain=stage===4?15:10;
      assert.equal(b.mana,mana+gain);assert.equal(b.reward.mana,gain);
      assert.deepEqual(b.reward.bonus??null,bonus);
      assert.equal(b.reward.gold,first.gold);
      const earned=first.gold+extra;
      totalBonusGold+=extra;
      assert.deepEqual(balances(s).map((v,i)=>v-before[i]),[earned,earned,+(award===book),+(award===draw),+(award===ticket)]);
      assert(!sim.battlePrize(b).bonus);
      if(stage>=4){
        const saved=reload(reload(s));
        assert.deepEqual(saved.battle,b);
        assert.deepEqual(balances(saved),balances(s));
      }
      assert(sim.battleValid(b));assert.equal(b.cleared[b.site],stage);
      if(!site.items.length)assert.equal(b.reward.items.length,0);
      sum.gold+=b.reward.gold;sum.items+=b.reward.items.length;sum.exp+=b.reward.exp;
      assert.deepEqual(b.board[5],tile('axe'));
      assert.equal(b.board.filter(sim.battleIsChest).length,n+Number(stage===5));
      if(stage===5)assert(['weaponChest','armorChest'].includes(b.reward.chest));
      else assert(!b.reward.chest);
      const board=structuredClone(b.board);
      assert(sim.battleProceed(s));
      if(stage===5){
        assert.equal(b.phase,'choice');const saved=reload(s);
        const legacy=structuredClone(s);
        legacy.battle.reward=null;legacy.battle.mana=mana;
        assert.equal(reload(reload(legacy)).battle.mana,mana+10);
        assert.deepEqual(saved.battle,b);s=saved;
        assert(sim.battleChoose(s.battle,n!==3,s.battle.skills[0]));
        assert(!sim.battleChoose(s.battle,true));
      }
      assert.deepEqual(s.battle.board,board);
      assert.equal(s.battle.mana,mana+gain);
      if(n<17||stage<5)assert.equal(s.battle.turnSummons,0);
    }
    if(n===0)assert.deepEqual(sum,{gold:195,items:8,exp:1064});
    totalExp+=sum.exp;
  }
  assert.equal(s.battle.phase,'ready');assert.equal(s.battle.site,sites[18].id);assert.equal(s.battle.skills.length,3);
  assert.equal(totalBonusGold,16500);assert.equal(totalExp,21294);
  assert.equal(s.innTickets,1);assert.equal(s.costume.tickets,2);
  assert.equal(s.guestWorld.items[book],1);
  assert.deepEqual(reload(s).battle,s.battle);
  // 식당이 없거나 이미 모든 요리를 배웠어도 책을 지급한다. 재도전, 이전 버전 결과에 소급 지급하지 않는다.
  const t=fresh(),b=t.battle;
  t.restaurantBuilt=true;t.guestWorld.recipes=sim.RECIPE_CATALOG.map(recipe=>recipe.id);
  t.guestWorld.items[book]=3;
  Object.assign(b,{site:sites[4].id,stage:5,foe:{name:sites[4].boss,hp:1}});
  use(t,'sword');
  assert.equal(reload(t).guestWorld.items[book],4);
  const old=structuredClone(t);
  delete old.battle.reward.bonus;old.guestWorld.items[book]=3;
  delete old.battle.reward.chest;delete old.battle.pendingChests;old.battle.board.fill(null);
  assert(!reload(old).battle.board.some(Boolean));
  assert.deepEqual(balances(reload(old)),balances(old));
  const before=balances(t);
  b.phase='player';b.foe.hp=1;b.reward=null;
  use(t,'sword');
  assert(!b.reward.bonus&&!b.reward.chest);
  assert.equal(b.board.filter(sim.battleIsChest).length,1);
  assert.deepEqual(balances(t),before);
}
// 상자는 마력과 소환 횟수에 상관없이 한 번에 하나씩, 합계 일곱 번만 열린다.
for(const [id,pool] of [['weaponChest',['sword','axe','bow']],['armorChest',['shield','helm','armor']]]){
  let s=fresh(),b=s.battle;
  b.board[31]={id,remaining:7};b.mana=0;b.turnSummons=20;
  assert(!sim.battleQueue(b,31));
  assert(!sim.battleValid({...b,queue:[b.board[31]]}));
  for(const remaining of [-1,0,8,2.5]){
    const copy=structuredClone(b);
    copy.board[31].remaining=remaining;
    assert(!sim.battleValid(copy));
  }
  const rng=math.random;
  for(const [n,r] of [0,.5999,.6,.8999,.9,.9999,.2].entries()){
    const rolls=[r,(n%3+.5)/3];
    math.random=()=>rolls.shift();
    const pos=sim.battleOpenChest(b,31);
    math.random=rng;
    assert(pos>=0);assert.deepEqual(b.board[pos],tile(pool[n%3],[1,1,2,2,3,3,1][n]));
    assert.equal(b.board[31].remaining??0,6-n);
    assert.equal(b.mana,0);assert.equal(b.turnSummons,20);
    s=reload(s);assert.deepEqual(s.battle,b);b=s.battle;
  }
  assert.equal(b.board.filter(Boolean).length,7);
  assert.equal(sim.battleOpenChest(b,31),-1);
  assert(!b.board.some(sim.battleIsChest));
  assert(sim.battleSort(b));
  b.board[67]={id,remaining:1};b.board[68]={id,remaining:4};
  assert(sim.battleMove(b,67,68));assert.equal(b.board[67].remaining,4);
  assert(sim.battleSort(b));assert.deepEqual(b.board.filter(sim.battleIsChest).map(m=>m.remaining),[4,1]);
}
// 보스 전투 중 판을 가득 채워도 미사용 주문과 기존 상자를 보존하고 빈칸이 생길 때 새 상자를 놓는다.
{
  const s=fresh(),b=s.battle;
  Object.assign(b,{stage:5,foe:{name:sites[0].boss,hp:1},skills:['punch','rest','focus']});
  prepare(s,tile('sword',7),tile('punch',3),tile('bow'));
  b.board.fill(tile());b.board[5]={id:'armorChest',remaining:4};b.board[6]=tile('punch',2);
  const before=structuredClone(b.board);
  assert(sim.battleUse(s));
  assert.deepEqual(b.board,before);
  assert.deepEqual(b.pendingChests,[b.reward.chest]);
  assert.equal(sim.battleOpenChest(b,5),-1);
  assert(sim.battleProceed(s));
  const next=reload(s);
  assert(sim.battleChoose(next.battle,true,'punch'));
  const resumed=reload(next),c=resumed.battle;
  assert.deepEqual(c.board,before);
  assert.deepEqual(c.queue,[tile('punch',3),tile('bow')]);
  assert(sim.battleStart(resumed));
  assert.equal(sim.battleOpenChest(c,5),-1);assert.deepEqual(c.board,before);
  for(const mode of ['queue','merge','trash']){
    const copy=structuredClone(c);
    assert(mode==='queue'?sim.battleQueue(copy,0):sim.battleMove(copy,0,mode==='merge'?1:'trash'));
    assert.deepEqual(copy.board[0],{id:b.reward.chest,remaining:7});
    assert.deepEqual(copy.pendingChests,[]);
    assert.deepEqual(copy.board[5],before[5]);
    assert(sim.battleValid(copy));
  }
  const defeated=structuredClone(c);
  defeated.hp=1;defeated.queue=[];
  assert(sim.battlePass(defeated));assert(sim.battleMonsterTurn(defeated));
  assert.equal(defeated.phase,'lost');assert(!defeated.board.some(Boolean));assert.deepEqual(defeated.pendingChests,[]);
  c.board[5].remaining=1;assert.equal(sim.battleOpenChest(c,5),5);
  assert(!sim.battleIsChest(c.board[5]));
  assert(sim.battleLose(c));assert(!c.board.some(Boolean));assert.deepEqual(c.pendingChests,[]);
}
// 안내가 끝날 때까지 원본에는 연습판이나 완료 기록이 남지 않는다.
function lesson(s){
  const before=structuredClone(s.battle);
  const game=sim.battlePractice(s),b=game.battle;
  assert(sim.battlePrepare(game)&&sim.battleStart(game));
  for(let n=0;n<6;n++)assert(sim.battleSummon(b,Date.now(),true));
  assert(!sim.battleSummon(b,Date.now(),true));
  assert.deepEqual(b.board.filter(Boolean).map(m=>m.id),['sword','sword','helm','helm','punch','punch']);
  assert.equal(b.mana,24);
  assert(sim.battleMove(b,23,24)&&sim.battleQueue(b,24));
  assert.deepEqual(b.queue,[{...tile('sword',2),from:24}]);
  assert(sim.battlePass(b)&&sim.battleUse(game));
  const interrupted=reload(s);
  assert(sim.battleGuideDue(interrupted));
  assert.deepEqual(interrupted.battle,before);
  assert(sim.battleMonsterTurn(b));
  assert.equal(b.mana,29);
  assert.equal(b.board.filter(m=>m?.borrowed).length,2);
  const practice=structuredClone(b);
  assert(sim.finishBattleGuide(s,game));
  assert(!sim.battleGuideDue(reload(s)));
  assert(!sim.finishBattleGuide(s,game));
  return practice;
}
{
  const s=sim.newState();
  s.inn=5;s.welcomeLevels=[2,3,5];
  assert(!sim.battleGuideDue(s));
  s.inn=6;
  assert(sim.battleGuideDue(s));
  const practice=lesson(s),b=s.battle;
  // 첫 전투를 이어가는 순간부터 투구만 남고 체력·마력·적과 턴은 그대로다.
  const expected=structuredClone(practice);
  expected.board[51]=expected.board[52]=null;
  assert.deepEqual(b,expected);
  assert.deepEqual(b.board.filter(Boolean),[tile('helm'),tile('helm')]);
  assert.deepEqual(b.skills,[]);
  assert.deepEqual(reload(s).battle,b);
  // 안내 도중이나 저장본에서 진심 펀치가 배운 목록에까지 들어간 경우.
  for(const marked of [true,false]){
    const wrong=structuredClone(practice);
    wrong.skills=['punch'];
    if(!marked)for(const i of [51,52])delete wrong.board[i].borrowed;
    const first=sim.newState();
    first.inn=6;
    first.battle.skills=['punch'];
    assert(sim.finishBattleGuide(first,{battle:structuredClone(wrong)}));
    assert.deepEqual(first.battle,expected);
    assert(sim.battleQueue(wrong,51));
    const recovered=reload({...s,battle:wrong});
    assert.deepEqual(recovered.battle,expected);
    assert.deepEqual(reload(recovered).battle,expected);
    for(let i=0;i<6;i++)assert(sim.battleSummon(recovered.battle));
    assert(!recovered.battle.board.some(m=>m?.id==='punch'));
  }
  const mixedSkills={...practice,skills:['rest','punch']};
  assert.deepEqual(reload({...s,battle:mixedSkills}).battle,{...expected,skills:['rest']});
  // 구판의 대여 수량과 스테이지 검증을 유지하고, 판·책장에 남은 대여분을 복원 시 회수한다.
  const extra=structuredClone(practice);
  extra.queue.push({...tile('punch'),borrowed:true});
  assert(!sim.battleValid(extra));
  assert(!sim.battleValid({...practice,stage:2}));
  for(const merged of [false,true]){
    const old=structuredClone(practice);
    if(merged)assert(sim.battleMove(old,51,52));
    assert.deepEqual(reload({...s,battle:old}).battle,expected);
    assert(sim.battleQueue(old,52));
    assert.deepEqual(reload({...s,battle:old}).battle,expected);
    assert(sim.battlePass(old));
    const resumed=reload({...s,battle:old});
    assert.deepEqual(resumed.battle,{...expected,phase:'enemy'});
    assert(sim.battleMonsterTurn(resumed.battle));
    assert.equal(resumed.battle.phase,'player');
  }
  const mixed=structuredClone(practice);
  assert(sim.battleQueue(mixed,51)&&sim.battleQueue(mixed,37)&&sim.battlePass(mixed));
  const resumed=reload({...s,battle:mixed});
  assert.equal(resumed.battle.phase,'casting');
  assert.deepEqual(resumed.battle.queue,[tile('helm')]);
  assert.equal(sim.battleUse(resumed).id,'helm');
  assert.equal(resumed.battle.phase,'enemy');
  for(let i=0;i<6;i++)assert(sim.battleSummon(b));
  assert(!b.board.some(m=>m?.id==='punch'));
}
{
  // 보스 보상으로 직접 배운 진심 펀치는 안내와 저장 복원 뒤에도 남는다.
  const s=fresh(),b=s.battle;
  Object.assign(b,{stage:5,foe:{name:sites[0].boss,hp:1}});
  use(s,'sword',7);
  assert(sim.battleProceed(s));
  b.offer='punch';
  assert(sim.battleChoose(b,true));
  assert.deepEqual(reload(s).battle.skills,['punch']);
  assert(sim.battleStart(s));
  s.inn=7;delete s.battleGuideDone;
  b.mana=32;b.turnSummons=6;
  b.board[24]=tile('punch',3);b.queue.push(tile('helm',2));
  const original=structuredClone(b);
  lesson(s);
  assert.deepEqual(reload(s).battle,original);
}
{
  // v1.9.1에서 싸우던 마법, 소환 수, 스킬, 보상과 진행은 적 체력이 바뀌어도 그대로다.
  for(const phase of ['ready','player','casting','enemy']){
    const old=fresh(['rest']),b=old.battle;
    b.phase=phase;b.foe.hp=390;b.mana=17;b.turnSummons=6;b.board[3]=tile('bow',3);
    if(phase==='casting')b.queue.push(tile('axe',2));
    const saved=reload(old);
    assert.deepEqual(saved.battle,{...b,foe:{...b.foe,hp:280}});
    assert.deepEqual([saved.keeper.lv,saved.keeper.exp,saved.gold],[old.keeper.lv,old.keeper.exp,old.gold]);
  }
}
{
  // v2.9 이전 공식으로 저장한 적: 전투 기록은 유지하고 체력만 새 최대치에 맞춘다.
  const second=sites[1],last=sites[17];
  const s=fresh(),b=s.battle,name=sim.battleMonster(second,1).names[0];
  b.site=second.id;b.cleared={[sites[0].id]:5};b.foe={name,hp:300};
  let r=reload(s).battle;
  assert.equal(r.site,second.id);assert.equal(r.phase,'player');assert.equal(r.foe.hp,280);
  assert.deepEqual(r.cleared,{[sites[0].id]:5});
  b.phase='ready';b.foe={name,hp:300};
  r=reload(s).battle;
  assert.equal(r.site,second.id);assert.equal(r.phase,'ready');assert.equal(r.foe.hp,sim.battleMonster(second,1).hp);
  b.site=last.id;b.phase='player';b.foe={name:sim.battleMonster(last,1).names[0],hp:830};
  r=reload(s).battle;
  // 최대 체력을 초과하는 옛 기록에 한해 싸우던 적은 새 최대치로 줄이고, 이미 깎인 체력은 그대로 둔다.
  assert.equal(r.site,last.id);assert.equal(r.phase,'player');assert.equal(r.foe.hp,570);
  b.foe.hp=300;
  assert.equal(reload(s).battle.foe.hp,300);
}
console.log('전투 OK · 운 100·재료 +1 0.5%/운 · F 18곳 90스테이지 · 개발판 스킬 31종 · 공개판 31종 · 소환/합성/턴 · 장비 상자/판 유지 · 중단/복구 · 정예 마력/보스 첫 보상/증강 · 6레벨 안내 종료 즉시 대여 회수/구판 복원');
