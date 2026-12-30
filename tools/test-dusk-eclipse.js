// node tools/test-dusk-eclipse.js — 실제 전투 장면 코드에서 영상 시각과 입력, 타이머만 제어한다.
'use strict';
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const dev=path.join(__dirname,'..','dev');
const html=fs.readFileSync(path.join(dev,'index.html'),'utf8');
const {clips,foes}=require('../dev/img/staff-fx/clips.json');
const extra=require('../dev/img/battle/enemies-e.json');
const read=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
const noop=()=>{};
let hidden=false,video,panel,timer,frame,listener,casts=0,saves=0,rounds=0,hits=0,fallback=0,drawn;
const ctx=new Proxy({
  createRadialGradient:()=>({addColorStop:noop}),
  drawImage:(sheet,...args)=>{drawn={sheet,args};}
},{get:(o,k)=>o[k]??noop});
const document={
  createElement(tag){
    if(tag==='video'){
      casts++;
      return video={style:{},currentTime:0,play(){this.paused=false;return Promise.resolve();},
        pause(){this.paused=true;},setAttribute:noop,removeAttribute:noop,load:noop};
    }
    if(tag==='canvas')return {getContext:()=>ctx};
    return panel={firstElementChild:{},lastElementChild:{},style:{},insertBefore:noop,remove(){this.removed=true;}};
  },
  addEventListener:(name,fn)=>{listener=fn;},
  removeEventListener:(name,fn)=>{assert.equal(fn,listener);listener=null;}
};
const v={ratio:1},b={phase:'enemy',hp:100,stage:5,shield:0,effects:{},foe:{hp:500},
  aid:{team:{dusk:{star:2,lv:100}},enemy:{},turn:8}};
let ultimate=true,reflect=false;
const reflected=[];
const env={
  Phaser:{Scene:class{}},syncCrewSpot:noop,state:{battle:b},battleView:v,btGame:()=>({battle:b}),btLab:null,btLesson:null,
  tab:'battle',document,asset:s=>s,musicContext:null,effectGain:null,effectVolume:75,syncMusic:noop,
  setTimeout:(fn,ms)=>ms===4500?(timer=fn):(frame=fn),
  clearTimeout:id=>{if(id===timer)timer=null;if(id===frame)frame=null;},BATTLE_SKILL:new Set(),
  reducedCharacterMotion:{matches:false},lightArt:false,lastTick:0,save:()=>saves++,
  battleMonsterTurn(){
    rounds++;b.phase='player';b.foe.hp-=ultimate?30:0;
    const notes=ultimate?['아브라케다브라 −30']:[];
    if(reflect)notes.push('임페리오 −10');
    return {ultimate,assist:notes.join(' · '),staff:{notes,hp:b.hp,foeHp:b.foe.hp,skip:false,enemyText:''},hit:0,blocked:0};
  }
};
const test=new Function(...Object.keys(env),read('function btDragonIntro(','function btSync(')+
  read('function btClip(','/* ---- modals ---- */')+
  '\nstaffFxSettle=()=>{};return {Scene:btScene(battleView),btDragonIntro,btDuskCast,pace:STAFF_PACE};')(...Object.values(env));
const scene=new test.Scene();
Object.assign(scene,{
  b,page:'fight',access:{},input:{enabled:true},host:{isConnected:true,append:noop},
  W:1000,H:750,scale:{width:1000,height:750},allowed:()=>!hidden,
  textures:{exists:()=>true,get:key=>({getSourceImage:()=>key})},
  staffFx:{clips,foes,has:()=>true,update:noop,play(name,star,{at=0}={}){
    if(name==='dusk-eclipse'){fallback++;return;}
    assert(!v.duskCast?.active);
    reflected.push({name,at});
  }},
  enemy:{active:true,getBounds:()=>({x:240,y:140,width:256,height:256})},
  opponent:{art:{frame:0}},foeMeter:{health:{active:true},max:500},
  tweens:{add:t=>{hits++;assert.equal(t.scaleX,b.foe.hp/500);}},
  time:{delayedCall:(ms,end)=>({ms,end,getElapsed:()=>ms,remove(dispatch){this.dispatch=dispatch;}})},fxLayer:{removeAll:noop},actionNotice:{removeAll:noop},
  live:{},showActionNotice:noop,stats:noop,paintBoard:noop,updateTools:noop,highlight:noop,draw:noop
});
function begin(){
  b.phase='enemy';scene.settle();scene.settle();
  assert(v.duskCast.active);assert.equal(scene.input.enabled,false);
  assert(!scene.delay);assert.equal(video.volume,.75);video.onplaying();
}
function finishStaff(){
  const step=scene.staffStep;
  assert.equal(step.id,'dusk');
  assert(!scene.delay&&scene.busy);
  hidden=true;scene.advanceStaffStep(step.at+5000);assert.equal(scene.staffStep,step);
  hidden=false;scene.advanceStaffStep(6000);assert(!scene.delay);
  scene.advanceStaffStep(6000+step.duration/test.pace-1);assert.equal(scene.staffStep,step);
  scene.advanceStaffStep(6001+step.duration/test.pace);
  assert(!scene.staffStep&&scene.delay&&scene.busy);
}
function end(){
  if(scene.staffStep)finishStaff();
  assert(!v.duskCast&&scene.input.enabled&&!scene.access.inert&&panel.removed&&!timer&&!frame&&!listener);
  scene.delay.end();assert(!scene.current&&!scene.delay);
}
begin();
const late=video.onended;
assert.match(video.src,/dusk-eclipse\.mp4\?h=[a-f0-9]{8}/);
hidden=true;listener();assert(video.paused&&!timer);
hidden=false;listener();assert(!video.paused&&timer);
// Phaser의 update가 한 번도 오지 않아도 영상과 같은 시계로 그린다.
video.currentTime=3.85;video.ontimeupdate();assert(!drawn);
video.currentTime=3.901;frame();assert(drawn&&hits===0);
// F등급 44종과 E등급 53종. 그림 크기와 여백이 달라도 몸 중심에 타격한다.
for(const [i,box] of [...foes,...extra.map(e=>e.box)].entries()){
  scene.opponent.art=i<foes.length?{frame:i}:{box};
  drawn=null;video.currentTime=4;frame();
  assert.equal(drawn.sheet,'staff-fx/dusk-eclipse_star2');
  const [sx,sy,,,x,y,w,h]=drawn.args;
  assert.equal(sx,576);assert.equal(sy,0);
  assert(Math.abs(x+w/2-240-(box[0]+box[2])/2)<.01);
  assert(Math.abs(y+h/2-140-(box[1]+box[3])/2)<.01);
}
assert.equal(hits,1);assert.equal(video.style.opacity,'0');
video.onended();late();finishStaff();
scene.current.duskEnd=performance.now()-1;scene.update();assert(scene.delay.dispatch);end();
assert.equal(fallback,0);assert.equal(rounds,1);assert.equal(saves,1);
b.aid.team.dusk.star=3;b.aid.turn=16;reflect=true;
begin();late();assert(v.duskCast.active);
video.currentTime=4.35;video.ontimeupdate();assert.equal(drawn.args[0],576);
assert.equal(drawn.sheet,'staff-fx/dusk-eclipse_star3');video.onended();end();
assert.equal(hits,2);assert.equal(casts,2);
assert.deepEqual(reflected,[{name:'dusk-imperio',at:0},{name:'dusk-imperio-hit',at:520}]);reflect=false;
for(const how of ['skip','error','timeout']){
  begin();const stale=video.onended;
  if(how==='skip')panel.lastElementChild.onclick();
  if(how==='error')video.onerror();
  if(how==='timeout')timer();
  stale();end();
}
assert.equal(fallback,3);assert.equal(rounds,5);assert.equal(saves,5);
env.reducedCharacterMotion.matches=true;b.phase='enemy';scene.settle();finishStaff();scene.delay.end();
env.reducedCharacterMotion.matches=false;ultimate=false;b.phase='enemy';scene.settle();scene.delay.end();
assert.equal(casts,5);assert.equal(rounds,7);assert.equal(saves,7);
// 처치로 전투가 끝나도 영상이 끝나기 전에는 보상 창을 열지 않는다.
let wins=0;scene.draw=()=>wins++;
ultimate=true;begin();b.phase='won';b.foe.hp=0;
video.currentTime=4.05;video.ontimeupdate();video.onended();assert.equal(wins,0);
end();assert.equal(wins,1);assert.equal(rounds,8);assert.equal(saves,8);
// 도구의 미리 보기는 전투 정산, 체력 막대와 무관하다.
const before=JSON.stringify(b),beforeHits=hits;
let previews=0;test.btDuskCast(v,scene,1,()=>previews++);video.onplaying();
video.currentTime=4;frame();assert.equal(drawn.sheet,'staff-fx/dusk-eclipse_star1');
video.onended();assert.equal(previews,1);assert.equal(before,JSON.stringify(b));
assert.equal(hits,beforeHits);assert.equal(saves,8);
ultimate=true;begin();const old=video.onended;v.duskCast.close();old();
assert(!scene.delay&&!listener&&!timer&&scene.input.enabled);
let started=0;scene.go=(page,walk)=>{assert.equal(page,'fight');assert(walk);started++;};
v.dragonIntro=test.btDragonIntro(v,scene);v.dragonIntro.start();
assert.match(video.src,/e-dragon\.mp4/);const finish=video.onended;
panel.lastElementChild.onclick();finish();assert.equal(started,1);
const live=fs.readFileSync(path.join(dev,'..','index.html'),'utf8');
assert(live.includes('function btDuskCast(')&&live.includes('dusk-eclipse.mp4'));
assert(fs.existsSync(path.join(dev,'..','img','encounters','dusk-eclipse.mp4')));
// 위아래 메뉴를 뺀 전투 영역에 모든 등급의 미리 보기 버튼이 들어간다.
const lab={run:1,star:3,game:{battle:{foe:{name:'고블린'}}}};
const {shows,draw}=new Function('btLab',read('const STAFF_FX_BUFFS=[','const STAFF_FX_GAP=')+read('const STAFF_FX_SHOWS=[','function staffFxPlan(')+
  read('function drawStaffFxLab(','function pressStaffFxLab(')+
  'return {shows:STAFF_FX_SHOWS,draw:drawStaffFxLab};')(lab);
for(const [W,H] of [[1000,607],[1280,660],[844,269],[740,229]]){
  for(lab.show=0;lab.show<shows.length;lab.show++){
    const targets=[];
    draw({W,H,split:Math.round(W*.55),font:15,buttons:[],cover:noop,shade:noop,column:noop,label:noop,
      button(action,caption,x,y,w,h){
        assert(y-h/2>=0&&y+h/2<=H&&x-w/2>=0&&x+w/2<=W&&h>0,[W,H,action,x,y,w,h].join('/'));
        targets.push(action);
        return {el:{setAttribute:noop},text:{setColor:noop},plate:{setFlipX:noop}};
      }});
    for(const id of ['fx-grade/레전드','fx-star/3','fx-foe/1','fx-play','fx-again'])assert(targets.includes(id));
  }
}
console.log('아브라케다브라 OK · 적 97종 · 반복 발동 · 적중 한 번 · 건너뛰기/오류/중단/동작 줄이기 · 드래곤 첫 조우');
