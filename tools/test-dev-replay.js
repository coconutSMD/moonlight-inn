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
  state=parseSave(s);
  ensureParties();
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
  [13,8*3600000,'normal'], [13,11*3600000+901,'normal'], [100,8*3600000,'normal']
];
for(const [i,args] of cases.entries()){
  const baseline=run(false,...args,192+i),fast=run(true,...args,192+i);
  assert.deepStrictEqual(fast.value,baseline.value);
  skipped+=fast.skipped;
}
assert.ok(skipped>0,'The accelerated path must actually run');
console.log('개발판 정산 비교 통과',cases.length,'가지 조건에서 진행 상황, 정산 내역, 난수 순서 일치');
