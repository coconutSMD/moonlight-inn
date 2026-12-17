// 개발판 F등급 전투 진행 시뮬레이션: 자동 플레이 봇이 dev/index.html의 LOGIC 구역을 그대로 써서 18곳을 차례로 깬다.
// node tools/sim-battle.js [인원=200] [시작 레벨=15]
//   매일 모험 경험치 DAILY(기본 1200)를 얻고 하루 ATT번(기본 3)까지 실패하며, 체력 성장은 무작위다.
//   PATCH='[["옛 코드","새 코드"]]'로 LOGIC 구역을 바꿔 다른 수치를 시험한다. TRACE=1이면 보스전 턴을 출력한다.
//   2026-12-17 개발판 v2.10 몬스터 공식은 이 도구로 골랐다(평균 시도 1.9~6.0, 18곳 약 21일).
const fs=require('node:fs'),path=require('node:path');
const repo=path.join(__dirname,'..'),RUNS=+(process.argv[2]||200),START_LV=+(process.argv[3]||15),STRAT=process.argv[4]||'hoard';
const html=fs.readFileSync(path.join(repo,'dev/index.html'),'utf8');
let logic=html.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
for(const [a,c] of JSON.parse(process.env.PATCH||'[]')){if(!logic.includes(a))throw new Error('패치 대상 없음: '+a);logic=logic.split(a).join(c);}
let seed=1,clock=1.8e12;
const math=Object.create(Math);
math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
const FakeDate=function(...a){return new Date(...(a.length?a:[clock]));};
FakeDate.now=()=>clock;FakeDate.UTC=Date.UTC;FakeDate.parse=Date.parse;
const G=new Function('Math','Date',logic+`
  const GAME_VERSION=DEV_VERSION;
  return {newState,keeperStats,keeperFrom,BATTLE_SITES,BATTLE_SKILL,BATTLE_ATTACK,BATTLE_GUARD,BATTLE_DAMAGE,BATTLE_SHIELD,
    battleMonster,battlePrepare,battleStart,battleSummon,battleMove,battleQueue,battleUse,battlePass,battleMonsterTurn,
    battleProceed,battleChoose,battleSite,battleOpenChest,battleIsChest,gainKeeperExp};
`)(math,FakeDate);
const {BATTLE_SKILL:SK,BATTLE_ATTACK:ATK,BATTLE_GUARD:GRD}=G;
const maxLv=id=>SK.has(id)?5:7;
const typeOf=id=>SK.get(id)?.type||(ATK[id]?'공격':'방어');

function mergeAll(b){
  for(let changed=true;changed;){
    changed=false;
    for(let i=0;i<b.board.length;i++){
      const a=b.board[i];if(!a||G.battleIsChest(a)||a.level>=maxLv(a.id))continue;
      const j=b.board.findIndex((m,k)=>k!==i&&m&&m.id===a.id&&m.level===a.level);
      if(j>=0){G.battleMove(b,j,i);changed=true;break;}
    }
  }
}
function attackValue(s,b,m){
  const st=G.keeperStats(s.keeper),sk=SK.get(m.id);
  const mult=sk?sk.values[m.level-1]:G.BATTLE_DAMAGE[m.level-1];
  return Math.max(1,Math.floor((st.atk+b.doping)*mult))*(sk?.hits||1);
}
function shieldValue(s,m){
  const st=G.keeperStats(s.keeper);
  return Math.max(1,(process.env.SHIELDROUND?Math.round:Math.floor)(st.hp*G.BATTLE_SHIELD[m.level-1]/100));
}
// 한 턴: 소환·합성 후 최대 3개 사용
function playTurn(s,stat){
  const b=s.battle;
  const openChests=()=>{for(let i=0;i<b.board.length;i++){while(G.battleIsChest(b.board[i])){if(G.battleOpenChest(b,i)<0)break;mergeAll(b);}}};
  openChests();
  while(G.battleSummon(b,clock)){stat.summons++;mergeAll(b);openChests();}
  const foeAtk=G.battleMonster(G.battleSite(b),b.stage).attack;
  const max=G.keeperStats(s.keeper).hp;
  const tiles=()=>b.board.map((m,i)=>m&&{m,i}).filter(Boolean);
  let slots=3,shield=0;
  const take=i=>{G.battleQueue(b,i);slots--;};
  // 1) 이번 공격으로 처치 가능하면 공격 우선
  let atks=tiles().filter(t=>typeOf(t.m.id)==='공격').sort((x,y)=>attackValue(s,b,y.m)-attackValue(s,b,x.m));
  const top=atks.slice(0,3).reduce((a,t)=>a+attackValue(s,b,t.m),0);
  const lethal=top>=b.foe.hp;
  if(!lethal){
    // 2) 맞으면 죽는 경우 방어/회복
    if(b.hp<=foeAtk){
      const guards=tiles().filter(t=>typeOf(t.m.id)==='방어').sort((x,y)=>shieldValue(s,x.m)-shieldValue(s,y.m));
      for(const g of guards){ if(slots<=1||shield>=foeAtk-b.hp+1)break;
        if(shieldValue(s,g.m)+shield>=foeAtk-b.hp+1||g===guards.at(-1)){take(g.i);shield+=shieldValue(s,g.m);} }
      const heals=tiles().filter(t=>typeOf(t.m.id)==='회복').sort((x,y)=>y.m.level-x.m.level);
      if(shield<foeAtk-b.hp+1&&heals.length&&slots>1)take(heals[0].i);
      // 그래도 부족하면 아무 방어나 모두
      for(const g of tiles().filter(t=>typeOf(t.m.id)==='방어').sort((x,y)=>shieldValue(s,y.m)-shieldValue(s,x.m))){
        if(slots<=1||shield>=foeAtk-b.hp+1)break;take(g.i);shield+=shieldValue(s,g.m);}
    }
  }
  // 3) 버프
  for(const t of tiles().filter(t=>typeOf(t.m.id)==='버프'))if(slots>1)take(t.i);
  // 4) 공격: hoard 전략은 높은 레벨만 쓰고 낮은 레벨은 합성용으로 남긴다
  atks=tiles().filter(t=>typeOf(t.m.id)==='공격').sort((x,y)=>attackValue(s,b,y.m)-attackValue(s,b,x.m));
  const full=!b.board.includes(null);
  for(const t of atks){
    if(slots<=0)break;
    const ok=STRAT==='greedy'||lethal||full||t.m.level>=Math.min(maxLv(t.m.id),4)||b.board.filter(Boolean).length>50;
    if(ok)take(t.i);
  }
  if(process.env.TRACE&&b.stage===5){const lv=b.board.filter(Boolean).map(m=>m.id[0]+m.level).sort().join(' ');console.log(`턴${stat.turns+1} 체력${b.hp} 적${b.foe.hp} 마력${b.mana} 사용[${b.queue.map(m=>m.id+m.level).join(',')}] 판:${lv}`);}
  G.battlePass(b);stat.turns++;
  while(b.phase==='casting')G.battleUse(s);
  if(b.phase==='enemy'){G.battleMonsterTurn(b,clock);}
  clock+=15000;
}


// ===== 진행형: 매일 경험치를 얻고 하루 ATT번까지 도전 =====
const DAILY=+(process.env.DAILY||1200),ATT=+(process.env.ATT||3),MAXDAY=+(process.env.MAXDAY||60);
function progress(){
  const s=G.newState();s.inn=6;s.battleGuideDone=true;s.innTickets=0;
  const ups=Array.from({length:START_LV-1},()=>math.random()<.5?'1':'2').join('');
  s.keeper=G.keeperFrom({lv:START_LV,hpUps:ups});
  const b=s.battle,N=G.BATTLE_SITES.length;
  const rec=G.BATTLE_SITES.map(()=>({tries:0,day:null,lv:0}));
  let day=0;
  while(day<MAXDAY&&b.phase!=='done'){
    day++;
    if(day>1)G.gainKeeperExp(s,DAILY,math.random);
    for(let a=0;a<ATT&&b.phase!=='done';a++){
      if(b.phase==='lost')G.battlePrepare(s,clock);
      G.battleStart(s);
      const si=G.battleSite(b).index;rec[si].tries++;
      // 한 번의 도전: 1~5스테이지
      while(true){
        let turns=0;
        while(b.phase==='player'&&turns++<200)playTurn(s,{turns:0,summons:0});
        if(b.phase==='won'&&b.stage<5){G.battleProceed(s,clock);G.battleStart(s);continue;}
        break;
      }
      if(b.phase==='won'){
        rec[si].day=day;rec[si].lv=s.keeper.lv;
        G.battleProceed(s,clock);G.battleChoose(b,b.skills.length<3,'',clock);
        a--; // 클리어하면 다음 모험지는 새 도전으로 세되 하루 횟수는 실패만 센다
      }else if(b.phase!=='lost'){break;}
    }
  }
  return rec;
}
const agg=G.BATTLE_SITES.map(()=>({n:0,tries:0,first:0,days:[],lv:0}));
for(let r=0;r<RUNS;r++){seed=r*7919+13;
  progress().forEach((x,i)=>{const a=agg[i];if(x.day!==null){a.n++;a.tries+=x.tries;a.first+=x.tries===1;a.days.push(x.day);a.lv+=x.lv;}});}
const med=v=>{if(!v.length)return '-';v.sort((x,y)=>x-y);return v[Math.floor(v.length/2)];};
console.log(`시작 Lv${START_LV}(체력 무작위) · 하루 경험치 ${DAILY} · 하루 실패 ${ATT}번까지 · ${RUNS}명 · 최대 ${MAXDAY}일`);
console.log('모험지     | 도달 | 첫판 | 평균시도 | 클리어 레벨 | 클리어 날(중앙값) | 보스 HP/공격');
agg.forEach((a,i)=>{const site=G.BATTLE_SITES[i],m=G.battleMonster(site,5);
  console.log(`${String(i+1).padStart(2)} ${site.grade} | ${(a.n/RUNS*100).toFixed(0).padStart(3)}% | ${a.n?(a.first/a.n*100).toFixed(0).padStart(3)+'%':'  - '} | ${a.n?(a.tries/a.n).toFixed(1).padStart(5):'    -'} | ${a.n?(a.lv/a.n).toFixed(1).padStart(5):'    -'} | ${String(med(a.days)).padStart(3)}일 | ${m.hp}/${m.attack}`);});
{const t=agg.map(a=>a.n?a.tries/a.n:99),d=agg.map(a=>med(a.days));
console.log('요약 | 시도: '+t.map(x=>x.toFixed(1)).join(' ')+' | 최대 '+Math.max(...t).toFixed(1)+' | 마지막 날 '+d.at(-1)+'일');
console.log('보스: '+G.BATTLE_SITES.map(s=>{const m=G.battleMonster(s,5);return m.hp+'/'+m.attack;}).join(' '));}
