// Use the actual public settlement code and an in-memory archive. No network or player data.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const logic=html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
function source(name){
  const start=html.indexOf('function '+name+'(');
  assert(start>=0);
  return html.slice(start,html.indexOf('\n}',start)+2);
}
const storage=new Map(),uploads=[];
let offline=true;
const game=new Function('localStorage','fetch','navigator','crypto',logic+source('createPlayArchive')+source('finishAdventure')+`
  const isIPad=false,storageKey=KEY,GAME_VERSION=PUBLIC_VERSION,ownsSession=true,lastTick=0;
  let advRun,advGame;
  function advBody(){return null}
  function tick(){}
  function commonCue(){}
  function updateDyn(){}
  function save(){}
  function start(){
    const archive=createPlayArchive();
    playObserver=archive.record;
    archive.enter();
    return archive;
  }
  state=newState();
  Object.assign(state,{inn:6,innkeeper:'test',playerId:'a'.repeat(32),innTickets:3});
  return {s:state,start,battleStart,battleSummon,battleRecharge,battlePass,battleMonsterTurn,battleEarn,
    battlePrepare,battleLose,battleProceed,battleRecover,newBattle,
    round(win,quit){
      advRun={gameId:'cards',grade:'일반',placeId:GUEST_ADVENTURES[0].id};
      finishAdventure(win,advRun,0,quit);
      finishAdventure(win,advRun,0,quit);
    }};
`)({getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},
  async(url,request)=>{
    if(url.includes('/auth/'))return {ok:true,json:()=>({user:{id:'mock'},access_token:'mock',refresh_token:'mock',expires_in:3600})};
    uploads.push(JSON.parse(request.body).save_data);
    return {ok:!offline,status:offline?503:201};
  },{userAgent:'mock'},require('node:crypto').webcrypto);
async function test(){
  const s=game.s,b=s.battle;
  const first=game.start();
  const send=async archive=>{archive.saved(JSON.stringify(s),true);return archive.waitForUpload()};
  game.round(true);game.round(false);game.round(false,true);
  const practice=game.newBattle();
  practice.phase='player';
  assert(game.battleSummon(practice,Date.now(),true));
  assert(game.battleStart(s));
  assert(!game.battleRecharge(s));
  for(let i=0;i<3;i++)assert(game.battleSummon(b));
  b.regenAt=Date.now()-300001;
  game.battleRecover(b);
  assert(game.battleRecharge(s));
  assert.equal(s.innTickets,2);
  game.battleEarn(s);
  assert(game.battleProceed(s));
  assert(game.battleStart(s));
  assert(game.battlePass(b));
  b.hp=1;
  game.battleMonsterTurn(b);
  assert.equal(b.phase,'lost');
  assert(game.battlePrepare(s));
  assert(game.battleStart(s));
  assert(game.battleLose(b,true));
  b.mana=5;
  assert(game.battlePrepare(s));
  assert(!await send(first));
  const events=uploads[0].playEvents;
  assert.equal(events.filter(e=>e.reason==='summon').length,3);
  assert.deepEqual(events.filter(e=>e.kind==='mini').map(e=>[e.reason,e.amount]),[['win',150],['loss',0],['quit',0]]);
  assert.deepEqual(events.filter(e=>e.kind==='battle').map(e=>e.reason),['start','win','start','loss','start','quit']);
  assert.equal(events.find(e=>e.kind==='battle'&&e.reason==='loss').stage,2);
  assert.equal(events.find(e=>e.reason==='ticket').amount,2);
  assert.equal(events.find(e=>e.reason==='regen').amount,1);
  assert.equal(events.find(e=>e.kind==='mana'&&e.reason==='clear').amount,10);
  assert.deepEqual(events.filter(e=>e.kind==='mana'&&e.reason==='retry').map(e=>[e.amount,e.after]),[[-10,30],[25,30]]);
  assert.equal(events.find(e=>e.kind==='ticket').amount,-1);
  assert(!('playEvents' in s));
  offline=false;
  const retry=game.start();
  assert(await send(retry));
  assert.deepEqual(uploads[1].playEvents.slice(0,events.length),events);
  assert(await send(retry));
  assert(!('playEvents' in uploads[2]));
  if(process.argv.includes('--fixture'))console.log(JSON.stringify(uploads[1].playEvents));
  else console.log('공개판 통계 OK · 승패와 포기, 마나, 티켓, 연습 제외, 저장 실패 후 재전송');
}
test().catch(error=>{console.error(error);process.exitCode=1});
