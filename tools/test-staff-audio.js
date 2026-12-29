// node tools/test-staff-audio.js — 실제 장면의 소리 예약을 오디오 장치 없이 검사한다.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const html=fs.readFileSync(__dirname+'/../dev/index.html','utf8');
const extract=(from,to)=>html.slice(html.indexOf(from),html.indexOf(to,html.indexOf(from)));
const setup=new Function('musicContext','musicVolume','effectVolume',`
  let drawPlayback=null;
  const effectGain={},$=()=>({}),activeMusic={audio:{paused:false}};
  function syncMusic(){activeMusic.audio.paused=!!drawPlayback;}
  class MutationObserver{observe(){} disconnect(){}}
  async function loadDrawSound(path){return {path,duration:path==='voice'?10:22};}
  const asset=path=>path;
  ${extract('const drawIntroBuffers=','function shopCostumeView(')}
  ${extract('function costumeDrawTimes','function createCostumeLoom')}
  ${extract('const STAFF_INTRO=','// 직원 뽑기를 연 동안 레전드')}
  ${extract('const STAFF_GLOWS=','const STAFF_COLORS=')}
  ${extract('function staffShowTimes','function createStaffShow')}
  function scene(grade,twist=false,late=false){
    const world=grade==='S'?{voice:'voice',score:'score',sfx:'sfx'}:{};
    const T=staffShowTimes(grade,twist,!!world.score),quick='ED'.includes(grade),{max,floor}=Math;
    ${extract('const tempo=staffShowTempo','let W=1280,seed=')}
    const times={burst:real(T.burst),cues:staffShowCues(T,real),card:real(T.card),line:T.line&&real(T.line)};
    const player=drawShowAudio({},late?null:STAFF_INTRO,{...world,voice:!late&&world.voice});
    player.begin({...times,end:times.card+1.05});
    return {player,times};
  }
  function costume(amounts){
    const player=drawShowAudio({},COSTUME_INTRO);
    const times=costumeDrawTimes(amounts);
    player.begin(times);
    return {player,times};
  }
  return {scene,costume,music:activeMusic.audio};
`);
function recorder(){
  const calls=[],ctx={currentTime:0,state:'running',destination:{},
    createGain:()=>({connect(){},gain:{cancelScheduledValues(){},setTargetAtTime(){},setValueAtTime(){},linearRampToValueAtTime(){}}}),
    createBufferSource:()=>({connect(){},stop(){},start(at,offset,length){calls.push({path:this.buffer.path,at,offset,length});}})};
  return {calls,ctx};
}
async function check(grade,twist,musicVolume,effectVolume){
  const {calls,ctx}=recorder();
  const {scene,music}=setup(ctx,musicVolume,effectVolume);
  const {player,times}=scene(grade,twist);
  assert(music.paused,'그림을 준비하는 동안 기본 음악이 나옵니다');
  await new Promise(resolve=>setImmediate(resolve));
  let t=0;
  for(let i=0;i<=(times.card+.1)*20;i++){
    ctx.currentTime=i/20;
    t=player.advance(t,i?50:0);
    player.play(t);
    assert(music.paused,'연출 중 기본 음악이 나옵니다');
  }
  const intro=calls.filter(c=>c.path.includes('lantern_score'));
  const cues=calls.filter(c=>c.path.includes('lantern_sfx'));
  assert.equal(intro.length,Number(!!musicVolume));
  assert.deepEqual(cues.map(c=>c.offset),effectVolume?times.cues.map(([,slot])=>slot*1.5):[]);
  for(const [i,cue] of cues.entries())assert(Math.abs(cue.at-times.cues[i][0])<.001);
  if(grade==='S'){
    for(const path of ['score','voice','sfx']){
      const parts=calls.filter(c=>c.path===path);
      assert.equal(parts.length,Number(!!(path==='score'?musicVolume:effectVolume)));
      if(parts.length)assert(Math.abs(parts[0].at-(path==='voice'?times.line:times.burst))<.001);
    }
    if(musicVolume)assert.equal(intro[0].length,times.burst);
    // 10회 뽑기의 다음 직원이 나왔을 때 이전 창이 닫혀도 상점 음악을 켜지 않는다.
    const next=scene('S',false,true).player;
    player.close();assert(music.paused);
    calls.length=0;
    await new Promise(resolve=>setImmediate(resolve));
    next.play(times.burst+4.3);
    assert(calls.every(c=>c.path==='score'||c.path==='sfx'));
    next.close();
  }else player.close();
  assert(!music.paused);
}
// 코스튬은 의상 수와 첫 중복, 마지막 중복의 자리에 맞춘다.
async function checkCostume(amounts,end,slots,musicVolume=35,effectVolume=35){
  const {calls,ctx}=recorder();
  const {costume,music}=setup(ctx,musicVolume,effectVolume);
  const {player,times}=costume(amounts);
  assert(music.paused);
  assert(Math.abs(times.end-end)<.001);
  await new Promise(resolve=>setImmediate(resolve));
  let t=0;
  for(let i=0;i<=Math.ceil(end*20);i++){
    ctx.currentTime=i/20;
    // 화면 시계가 0.12초 밀려도 음악과 효과음의 간격이 바뀌면 안 된다.
    t=player.advance(t,i===0?0:i===5?170:50);
    player.play(t);
    if(musicVolume||effectVolume)assert(Math.abs(t-ctx.currentTime)<.001);
  }
  assert(!music.paused);
  const musicCalls=calls.filter(c=>c.path.endsWith('silk.m4a'));
  assert.equal(musicCalls.length,Number(!!musicVolume));
  if(musicVolume)assert(Math.abs(musicCalls[0].length-end)<.001);
  const fx=calls.filter(c=>c.path.endsWith('weave.m4a'));
  assert.deepEqual(fx.map(c=>c.offset/1.5),effectVolume?slots:[]);
  for(const [i,cue] of fx.entries())assert(Math.abs(cue.at-times.cues[i][0])<.001);
  assert.equal(calls.length,musicCalls.length+fx.length);
}
async function checkFrostSound(){
  const plays=[],bus={},files=[];
  const context={currentTime:7,state:'running',createBufferSource(){
    return {
      connect(dest){this.bus=dest;},disconnect(){this.bus=null;},
      start(when,offset){plays.push({when,offset,bus:this.bus});},
      stop(){this.stopped=true;}
    };
  }};
  const load=async path=>{files.push(path);return {duration:2.4};};
  const create=new Function('musicContext','effectGain','effectVolume','loadDrawSound',`
    const asset=p=>p;
    return new class {
      allowed(){return true;}
      ${extract('    warmFrostSound(){','    frostRise(){')}
    }
  `);
  const s=create(context,bus,40,load),rise={start:500};
  let elapsed=0;
  s.current={rise};s.delay={getElapsed:()=>elapsed};
  s.warmFrostSound();
  await s.frostClip;
  async function play(){s.playFrostSound(rise);await Promise.resolve();}
  await play();await play();
  assert.deepEqual(plays,[{when:7.5,offset:0,bus}]);
  const source=s.frostSource;
  s.stopFrostSound();
  assert(source.stopped&&!source.bus);
  elapsed=1400;await play();
  assert.deepEqual(plays[1],{when:7,offset:.9,bus});
  s.stopFrostSound();
  elapsed=2900;await play();
  elapsed=100;s.current=null;await play();
  assert.equal(plays.length,2);
  create(context,bus,0,load).warmFrostSound();
  assert.deepEqual(files,['audio/frost-rise.mp3']);
}
(async()=>{
  await checkFrostSound();
  console.log('서리 드래곤 소리 OK · 직원 연출 대기, 중복 방지, 중단·복귀와 음소거');
  const six=[0,1,3,3,3,3,3,4];
  await checkCostume([0],2.78,[0,1,2]);
  await checkCostume([1],5.32,[0,1,2,5,6]);
  await checkCostume([0,0,0,0,0,0],3.36,six);
  for(const [m,f] of [[35,35],[0,40],[40,0],[0,0]]){
    await checkCostume([0,1,0,0,2,0],6.205,[...six,5,6],m,f);
  }
  console.log('코스튬 뽑기 소리 OK · 1회, 5+1회, 조각 변환, 음소거, 재생 시각');
  for(const grade of 'EDCAS')await check(grade,false,35,35);
  for(const [music,effect] of [[35,35],[0,40],[40,0],[0,0]])await check('S',true,music,effect);
  console.log('직원 뽑기 소리 OK · 5등급, 레전드 두 경로, 음악·효과음 음소거, 연속 뽑기');
})().catch(error=>{console.error(error);process.exitCode=1;});
