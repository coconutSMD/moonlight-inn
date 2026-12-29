// node tools/test-public-affinity.js [격리해서 만든 다음 공개판 index.html]
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const read=file=>fs.readFileSync(file,'utf8').split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
const source=process.argv[2]?read(process.argv[2]):read(path.join(__dirname,'../dev/index.html')).replace("const EDITION='dev';","const EDITION='public';");
const g=new Function(source+`
  const GAME_VERSION=PUBLIC_VERSION;
  return {PUBLIC,newState,GUESTS,kstDay,affinityTargetMs,recordGuestVisit,
    load(s){return state=parseSave(JSON.stringify(s))}};
`)();
assert.ok(g.PUBLIC);
const day=86400000,at=Date.UTC(2026,11,20),bami=g.GUESTS.find(x=>x.id==='bami');
function old(days,visits,hearts){
  const s=g.newState();
  Object.assign(s,{inn:5,openingCue:'',guestGrowthSeed:321,dodoringLetter:'read',lastSeen:at,
    discovered:['bami','dodoring'],seen:{바미:visits,도도링:1},affinity:{bami:hearts}});
  s.keeper.since=g.kstDay(at)-days;
  s.guestWorld.introduced=s.discovered.slice();
  s.guestWorld.merchantGuide='read';
  return s;
}
for(const [days,visits,hearts,want] of [
  [6,500,4,1],[7,6,1,1],[7,7,1,2],[10,100,4,2],[44,100,4,2],[45,50,2,3],
  [90,69,3,3],[90,70,4,4],[179,150,4,4],[180,99,4,4],[180,100,4,5]
]){
  let s=g.load(old(days,visits,hearts));
  assert.equal(s.affinity.bami,want,days+'일 / '+visits+'회');
  assert.equal(s.affinity.dodoring,1);
  const j=s.guestJournals.bami;
  assert.equal(j.affinityAt,at);
  assert.equal(j.affinityMs,Math.min(days,3*(visits-1),180)*day);
  s.lastSeen=at+10*day;
  s=g.load(s);
  assert.equal(s.affinity.bami,want);
  assert.equal(s.guestJournals.bami.affinityMs,j.affinityMs);
}
{
  const sample=old(10,71,3);
  sample.evolution.bami=3;
  sample.guestWorld.relics.bami=1;
  sample.guestJournals.bami.known=['affinity:2','affinity:3'];
  sample.guestWorld.items.twig=8;
  sample.affinityNotices=[{guestId:'bami',hearts:4,afterVisit:70,returnGift:{id:'twig',grade:'일반',name:'나뭇가지'}}];
  const s=g.load(sample);
  assert.equal(s.affinity.bami,2);
  assert.equal(s.evolution.bami,3);
  assert.equal(s.guestWorld.relics.bami,1);
  assert.deepEqual(s.guestJournals.bami.known,sample.guestJournals.bami.known);
  assert.deepEqual(s.affinityNotices,[]);
  assert.equal(s.guestWorld.items.twig,9);
  assert.equal(g.load(s).guestWorld.items.twig,9);
  sample.affinity.bami=4;
  sample.affinityNotices[0].shown=true;
  assert.equal(g.load(sample).guestWorld.items.twig,8);
}
{
  const s=old(50,60,3);
  s.attendance.first=s.keeper.since;
  delete s.keeper;
  assert.equal(g.load(s).affinity.bami,3);
  delete s.attendance;
  s.t=9*day;
  assert.equal(g.load(s).affinity.bami,2);
  // 이미 새 계산으로 쌓인 기간은 다시 추정하지 않는다.
  Object.assign(s.guestJournals.bami,{affinityAt:at,affinityMs:47*day});
  const loaded=g.load(s);
  assert.equal(loaded.affinity.bami,3);
  assert.equal(loaded.guestJournals.bami.affinityMs,47*day);
  g.recordGuestVisit(bami,at+day);
  assert.equal(g.load(loaded).guestJournals.bami.affinityMs,48*day);
}
console.log('공개판 손님 친밀도 이관·한 번만 정산·선물·이야기·진화 보존 OK');
