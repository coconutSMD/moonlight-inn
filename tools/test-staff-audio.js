// node tools/test-staff-audio.js — 실제 장면의 소리 예약을 오디오 장치 없이 검사한다.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const html=fs.readFileSync(__dirname+'/../dev/index.html','utf8');
const extract=(from,to)=>html.slice(html.indexOf(from),html.indexOf(to,html.indexOf(from)));
const setup=new Function('musicContext','musicVolume','effectVolume',`
  let staffPlayback=null;
  const effectGain={},$=()=>({}),activeMusic={audio:{paused:false}};
  function syncMusic(){activeMusic.audio.paused=!!staffPlayback;}
  class MutationObserver{observe(){} disconnect(){}}
  async function loadStaffSound(path){return {path,duration:path==='voice'?10:22};}
  ${extract('const STAFF_INTRO=','// 직원 뽑기를 연 동안 레전드')}
  ${extract('const STAFF_GLOWS=','const STAFF_COLORS=')}
  ${extract('function staffShowTimes','function createStaffShow')}
  function scene(grade,twist=false,late=false){
    const world=grade==='S'?{voice:'voice',score:'score',sfx:'sfx'}:{};
    const T=staffShowTimes(grade,twist,!!world.score),quick='ED'.includes(grade),{max,floor}=Math;
    ${extract('const tempo=staffShowTempo','let W=1280,seed=')}
    const times={burst:real(T.burst),cues:staffShowCues(T,real),card:real(T.card),line:T.line&&real(T.line)};
    const player=staffShowAudio({},world,!late&&world.voice,late);
    player.begin(times);
    return {player,times};
  }
  return {scene,music:activeMusic.audio};
`);
async function check(grade,twist,musicVolume,effectVolume){
  const calls=[],ctx={currentTime:0,state:'running',destination:{},
    createGain:()=>({connect(){},gain:{cancelScheduledValues(){},setTargetAtTime(){},setValueAtTime(){},linearRampToValueAtTime(){}}}),
    createBufferSource:()=>({connect(){},stop(){},start(at,offset,length){calls.push({path:this.buffer.path,at,offset,length});}})};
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
(async()=>{
  for(const grade of 'EDCAS')await check(grade,false,35,35);
  for(const [music,effect] of [[35,35],[0,40],[40,0],[0,0]])await check('S',true,music,effect);
  console.log('직원 뽑기 소리 OK · 5등급, 레전드 두 경로, 음악·효과음 음소거, 연속 뽑기');
})().catch(error=>{console.error(error);process.exitCode=1;});
