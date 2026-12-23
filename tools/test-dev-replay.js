// Run the same inn with and without quiet-interval skipping. Compare results, not CPU timings.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
const clock = class extends Date { static now() { return 1797070200000; } };
const trial = new Function('Date','Math','skip','total','ms','scenario', logic + `
  const template=GUESTS.find(g=>g.id==='danhong');
  while(GUESTS.length<total){
    const n=GUESTS.length+1;
    GUESTS.push({...template,id:'visitor'+n,name:'시험'+n,number:n});
  }
  const ids=GUESTS.map(g=>g.id);
  const s=newState();
  Object.assign(s,{innkeeper:'솔잎',inn:6,openingCue:'',dodoringLetter:'read',boardBuilt:true,
    hotSpringLevel:2,restaurantBuilt:true,restaurantLevel:1,gold:4000,discovered:ids,
    seen:Object.fromEntries(GUESTS.map(g=>[g.name,3]))});
  Object.assign(s.guestWorld,{introduced:ids,merchantGuide:'read',guestbookGuide:'read',itemGuide:'read',
    preferenceGuide:'read',bagUnlocked:true});
  if(scenario==='work'){
    s.inn=5;
    s.buildEnd=30*60000+1205;
  }
  if(scenario==='early'){
    s.inn=1;s.boardBuilt=false;s.hotSpringLevel=0;s.restaurantBuilt=false;s.restaurantLevel=0;
    s.discovered=s.guestWorld.introduced=['dodoring'];s.seen={'도도링':1};
    s.buildEnd=39001;
  }
  if(scenario==='farm'){
    s.inn=7;
    s.farmBuildEnd=65001;
  }
  if(scenario==='sauna'){
    s.inn=9;
    s.saunaLevel=2;
    s.saunaBuildEnd=2*3600000;
  }
  state=parseSave(s);
  ensureParties();
  if(scenario==='farm'){
    // Keep all six rooms occupied across the exact instant the farm finishes.
    // Do not rely on random visits filling every room with the current guest roster.
    state.guestWorld.waiting=[];
    for(const [i,g] of GUESTS.entries()){
      if(i<roomCap()){
        state.guestJournals[g.id].trip=null;
        const stay=makeStay(g,{id:state.gid++,total:3600000,left:3600000,seed:0,extraRolls:0,wantsService:false});
        stay.roomRate=roomRate();
        state.guests.push(stay);
      }else state.guestJournals[g.id].trip={leftMs:3600000};
    }
  }
  const original=skipQuietStays;
  let skipped=0;
  skipQuietStays=(...args)=>{
    if(!skip)return 0;
    const dt=original(...args);
    skipped+=dt;
    return dt;
  };
  const report=advance(ms,true,undefined,Date.now());
  return {state,report,skipped};
`);
function run(skip,total,ms,scenario,seed){
  const math=Object.create(Math);
  math.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const {state,report,skipped}=trial(clock,math,skip,total,ms,scenario);
  return {value:{state,report,seed},skipped};
}
let skipped=0;
const cases=[
  [13,590013,'normal'], [13,600010,'early'], [13,2*3600000+773,'work'],
  [13,8*3600000,'normal'], [13,11*3600000+901,'normal'], [100,8*3600000,'normal'], [19,120000,'farm'],
  [22,3*3600000,'sauna']
];
for(const [i,args] of cases.entries()){
  const baseline=run(false,...args,192+i),fast=run(true,...args,192+i);
  assert.deepStrictEqual(fast.value,baseline.value);
  if(args[2]==='farm'){
    assert.equal(fast.value.state.farmLevel,1);
    assert.equal(fast.value.state.farmBuildEnd,0);
    assert.ok(fast.skipped>0);
  }
  if(args[2]==='sauna'){
    assert.equal(fast.value.state.saunaLevel,3);
    assert.equal(fast.value.state.saunaBuildEnd,0);
    assert.equal(fast.value.state.buildNotices.filter(id=>id==='sauna:3').length,1);
  }
  skipped+=fast.skipped;
}
assert.ok(skipped>0,'The accelerated path must actually run');
console.log('개발판 정산 비교 통과',cases.length,'가지 조건에서 진행 상황, 정산 내역, 난수 순서 일치');
