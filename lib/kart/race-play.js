// 카트 한 판을 진행한다: 시작 애니메이션, 신호등, 조작, 소리, 화면 판, 완주 무대.
// 달리는 규칙은 race-logic.js, 그림은 race-view.js, 화면 판의 모양은 race-hud.js가 맡는다.
// 여관(dev/index.html의 playKart)과는 start()에 넘기는 함수로만 이야기한다. 장면은 만드는 데 오래 걸려서 다시 도전할 때 그대로 쓴다.
window.createKartGame=(function(Race){
'use strict';
const {TUNE,locate,buildTrack,newRace,stepRace,newPilot,pilot,resetKart,clamp,wrap}=Race;
const LAPS=2,STEP=1/120,READY=3.05; // READY: 시작 애니메이션이 끝나고 출발하기까지의 초
const sec=cs=>(cs/100).toFixed(2);
let muted=false; // 소리 단추. 게임을 켜 둔 동안 기억한다

// ---- 소리 ----
// 여관 음악과 같은 출력(audio)에 얹고, 설정의 효과음 음량(0~100%)을 따른다.
// 모량여관 카트 · 짧은 신호와 연속 주행음을 따로 제어한다.
// 시간 단위는 초, k.v는 m/s, k.slip은 라디안이다.
function makeDrive(ctx,buffers,destination){
  const loops={},sources=new Set(),last={},clamp=(x,max=1)=>Math.min(max,Math.max(x,0));
  const line=ctx.createGain(),road=ctx.createGain(),fx=ctx.createGain();
  road.connect(line);fx.connect(line);line.connect(destination);
  let pendingWindow=null,running=false,prevV=0,prevT=-1,finishAt=Infinity;
  const pick=(n,d=0)=>n??d;
  function layer(id){
    const b=buffers[id];if(!b)return;
    const src=ctx.createBufferSource(),vol=ctx.createGain(),pan=ctx.createStereoPanner();
    src.buffer=b;src.loop=true;vol.gain.value=0;src.connect(vol).connect(pan).connect(road);
    src.start();loops[id]={src,vol,pan};
  }

  function set(id,t,level,rate,pan=0,tc=.057){
    if(!loops[id])layer(id); // 느리게 도착한 주행음은 다음 화면부터 합류한다.
    const l=loops[id];if(!l)return;
    l.vol.gain.setTargetAtTime(level,t,tc);l.src.playbackRate.setTargetAtTime(rate,t,tc);
    l.pan.pan.setTargetAtTime(pan,t,.06)
  }
  function cue(key,k={},t=ctx.currentTime){
    if(t>=finishAt&&!['swipe','stamp','tick','best'].includes(key))return;
    if(key==='hit'||key==='lose'){
      const j=pick(k.jolt,.6);
      cue(j>.52?'crash':'bump',k,t);
      if(key==='hit')return
    }
    const id=key==='bump'?'hit':key;
    if(!buffers[id]){
      if(id==='finish'||id==='timeout'){finishAt=t;coast(t);}
      return;
    }
    // 충전이나 점화가 준비 신호와 한 프레임에 붙으면 준비 신호를 생략한다.
    if(['full','mini','boost'].includes(id)&&pendingWindow&&t-pendingWindow.at<.052){
      try{pendingWindow.src.stop(t)}catch{}pendingWindow=null
    }
    const cool={drag:.4,drift:.12,hit:.14,crash:.21,cut:.1,link:.12,window:.17,tick:.045,full:.23};
    if(t-(last[id]??-10)<(cool[id]??.04))return;
    if((id==='window'||id==='drag')&&t-(last.full??-10)<.19)return;
    last[id]=t;
    const impact=id==='hit'||id==='crash',short=['cut','double','drift','flip','drag'].includes(id),j=clamp(pick(k.jolt,.6));
    const src=ctx.createBufferSource(),g=ctx.createGain(),pan=ctx.createStereoPanner();src.buffer=buffers[id];
    let level=({count:.82,go:.85,boost:.52,crash:.49,hit:.60,start:.62,mini:.59,link:.77,window:.86,drift:.76,stamp:.9,tick:.73,lose:.7,finish:.94}[id]??.92);
    if(id==='cut'&&t-(last.mini??-10)<.09)level*=.33;
    if(id==='full'&&t-(last.boost??-10)<.12)level*=.55;
    if(impact)level*=.59+.58*j;
    g.gain.value=level;pan.pan.value=impact ? .27*(k.joltSide||0):short ? .20*(k.driftDir||0):0;
    src.playbackRate.value=impact?1.095-.22*j:id==='link'?1.025+.055*clamp((k.links||2)-2,5):id==='tick' ? .95+.21*(k.at||0):short ? .95+.1*clamp((k.v||0)/51):1;
    src.connect(g).connect(pan).connect(fx);sources.add(src);
    src.onended=()=>{sources.delete(src);src.disconnect();g.disconnect();pan.disconnect()};
    if(id==='window')pendingWindow={src,at:t};
    src.start(t+(id==='lose' ? .058:id==='window' ? .052:0));
    if(id==='finish'||id==='timeout'){finishAt=t;coast(t)}
  }
  function coast(t){road.gain.setTargetAtTime(0,t,.23);running=false}
  function run(k,input={},clock=1,t=ctx.currentTime){
    if(t>=finishAt)return;
    if(!running){road.gain.setTargetAtTime(1,t,.038);running=true}
    const v=Math.abs(k.v||0),u=clamp(v/44,1.36),ds=prevT>=0?Math.max(.008,t-prevT):.016;
    const decel=clamp((prevV-v)/ds/29);prevV=v;prevT=t;
    const gas=clock<0?0:input.gas===false?0:1;
    const boost=clamp((k.boost||0)*5),launch=clamp((k.start||0)*4),mini=clamp((k.mini||0)*8),power=Math.max(boost,.54*launch,.57*mini);
    const slip=k.drifting?clamp(Math.abs(k.slip)/.79)*clamp(v/32):0;
    const brake=(input.brake ? .58:0)*clamp(v/34),drag=Math.max(brake,slip);
    const gravel=k.offroad?1:0,turn=clamp(Math.abs(k.steer||0))*(k.steer<0?-1:1);
    const lift=clock<0 ? .12*Math.max(0,Math.sin(clock*4.1+1.5))**4:0;
    const rev=.69+1.13*Math.pow(u,.83)+.09*gas+.12*slip+.093*power+lift-.06*decel+.008*u*Math.sin(8*t);
    const load=gas*(1-.77*decel);
    set('motor',t,.232+.044*u+.046*load+.042*power+.11*lift,rev,0,.087);
    set('intake',t,.033+.052*u+.079*load+.056*power+.21*lift,rev,0,.087);
    set('roll',t,(.14-.092*gravel)*clamp(u*1.25),.69+.49*u,.09*turn);
    set('wind',t,.096*Math.pow(u,1.92),.76+.34*u,-.06*turn,.095);
    set('dirt',t,(.272+.058*decel)*gravel*clamp(v/15),.66+.61*u,.16*Math.sign(k.side||0),.032);
    set('skid',t,.39*Math.pow(drag,.75)*(1-.51*gravel),.67+.215*u+.269*drag,-.23*(k.driftDir||turn),.035);
    set('jet',t,.325*power,.78+.34*u+.085*mini,0,.075);
  }
  function quiet(t=ctx.currentTime){
    running=false;prevT=-1;finishAt=Infinity;pendingWindow=null;
    for(const k in last)delete last[k];
    road.gain.cancelScheduledValues(t);road.gain.setTargetAtTime(0,t,.013);
    for(const {vol} of Object.values(loops))vol.gain.setTargetAtTime(0,t,.014);
    for(const s of sources){try{s.stop(t)}catch{}}sources.clear()
  }
  function close(){quiet();for(const {src} of Object.values(loops)){src.stop();src.disconnect()}line.disconnect()}
  return {run,cue,quiet,close}
}
// 먼저 쓸 소리부터 네 개씩 받는다. 한 파일이 늦거나 없어도 출발은 기다리지 않는다.
const soundFiles='count motor intake go start roll wind swipe skid drift cut window full mini boost jet link flip double drag hit crash dirt lose lap timeout finish tick stamp best'.split(' ');
function makeSound(audio,volume,sample){
  const buffers=Object.create(null);
  let ctx=null,drive=null,out=null,loading=false,disabled=false,previous=0;
  function prepare(){
    const c=audio();
    if(loading||!c||!sample||!volume())return;
    const queue=soundFiles.filter(id=>!buffers[id]);
    if(!queue.length)return;
    loading=true;
    async function worker(){
      while(queue.length){
        const id=queue.shift();
        try{
          const res=await fetch(sample(id),{priority:'low'});
          if(res.ok)buffers[id]=await c.decodeAudioData(await res.arrayBuffer());
        }catch{} // 네트워크와 음원 오류는 다음 판에서 다시 시도한다.
      }
    }
    Promise.all(Array.from({length:4},worker)).finally(()=>{loading=false;});
  }
  function close(){
    drive?.close();out?.disconnect();drive=out=ctx=null;
  }
  function quiet(){drive?.quiet();}
  function open(){
    const current=audio(),level=muted||document.hidden?0:volume();
    if(!current||current.state!=='running'||!level||disabled){
      if(drive)close();
      return false;
    }
    if(ctx!==current){
      close();ctx=current;prepare();
      out=ctx.createGain();previous=level;out.gain.value=level/100;
      out.connect(ctx.destination);drive=makeDrive(ctx,buffers,out);
    }else if(previous!==level){
      previous=level;out.gain.setTargetAtTime(level/100,ctx.currentTime,.03);
    }
    return true;
  }
  function failed(){disabled=true;close();}
  return {prepare,quiet,close,
    run(k,input,time){try{if(open())drive.run(k,input,time);}catch{failed();}},
    cue(key,k,delay=0){try{if(open())drive.cue(key,k,ctx.currentTime+delay);}catch{failed();}}
  };
}

// 오래 걸리는 일(steps)을 조금씩 이어서 한다. 한 번에 하면 몇 초 동안 화면이 멈춰 버튼이 눌리지 않는다.
// steps.next()는 지금까지 한 몫(0~1)을 내놓는다. null이면 그래픽 장치가 일을 마치기를 기다리는 중이다.
const SLICE=10,door=new MessageChannel(),queue=[];door.port1.onmessage=()=>queue.shift()();
const breathe=long=>new Promise(ok=>{if(long)setTimeout(ok,6);else{queue.push(ok);door.port2.postMessage(0);}});
async function work(steps,told){
  for(let began=performance.now();;){
    const {done,value}=steps.next();if(done)return value;
    if(typeof value==='number')told(value);
    if(value===null||performance.now()-began>SLICE){await breathe(value===null);began=performance.now();}
  }
}

// brush: 붓자국 그림 주소, calm: 움직임을 줄인 화면, light: 가벼운 화면, audio·volume: 여관의 소리 출력과 음량,
// keys: 누른 키가 하는 일(KeyboardEvent.code → gas·brake·left·right·drift·boost·rescue). 설정에서 바꿀 수 있어 판을 시작할 때마다 받는다,
// pads: 설정에서 옮긴 화면 버튼의 자리와 크기({이름:{x,y,size}}). 없는 버튼은 처음 자리다,
// hold: 화면이 세로라 멈춰야 하는지, onLeave: 놀이 칸이 사라져 장면이 쉬게 됐을 때, loading(0~1): 장면을 얼마나 만들었는지. 1이면 다 됐다
return function createKartGame({brush='',calm=false,light=false,audio=()=>null,volume=()=>0,sample=null,keys=()=>({}),pads=()=>({}),hold=()=>false,onLeave=()=>{},loading=()=>{}}={}){
  const track=buildTrack(),sound=makeSound(audio,volume,sample),root=document.createElement('div');
  if(!document.getElementById('kart-style')){const s=document.createElement('style');s.id='kart-style';s.textContent=window.KartHud.CSS;document.head.append(s);}
  root.className='kt';root.innerHTML=window.KartHud.HTML;root.style.setProperty('--brush','url("'+new URL(brush,document.baseURI).href+'")');
  const $=name=>root.querySelector('.kt-'+name),all=name=>[...root.querySelectorAll('.kt-'+name)];
  let view=null,canvas=null,look=null,worn='',lost=false,warm=false,tuned=false,reviving=false,dead=false,making=Promise.resolve();
  // mode: film(시작 애니메이션) → race(신호등과 두 바퀴) → stage(완주 무대)
  let opts=null,mode='',race=null,film=0,paused=false,out=false,robot=null,raf=0,timers=[];
  const later=(ms,fn)=>timers.push(setTimeout(fn,ms));

  // ---- 장면 ----
  // 로딩 막대 뒤에서 차례로 만든다: 풍경과 카트 → 주인의 차림 → 미리 그려 보기 → 이 기기에 맞는 화질.
  // 끝난 일은 건너뛴다. 로딩 중에 포기하고 다시 열면 만들던 데서 이어진다.
  async function make(outfit,owner){
    const step=(from,to)=>part=>{if(dead)throw Error('gone');loading(from+(to-from)*part);};
    if(!view||lost){
      const old=canvas;try{view?.destroy();}catch{}view=null;warm=tuned=false;
      canvas=document.createElement('canvas');canvas.className='kt-view';canvas.setAttribute('aria-hidden','true');
      canvas.addEventListener('webglcontextlost',e=>{if(e.target===canvas)lost=true;});
      if(old?.isConnected)old.replaceWith(canvas);lost=false;
      const made=await work(window.createRaceView(canvas,track,calm),step(0,.55));
      view=made;if(light)view.light();if(look)view.dress(look);
    }
    if(owner&&worn!==outfit){look=await work(await owner(),step(.55,.62));view.dress(look);worn=outfit;warm=false;}
    const k=newRace(track,LAPS,false).kart,field=root.parentNode;
    if(!warm){await work(view.warm(k),step(.62,.93));warm=true;}
    // 화질은 놀이 칸의 크기로 재므로, 그사이 칸이 사라졌으면 다음에 열 때 잰다.
    if(!tuned&&field?.clientWidth){
      if(!canvas.isConnected)root.before(canvas);
      view.resize(field.clientWidth,field.clientHeight);await work(view.tune(k),step(.93,.98));
      if(!calm)for(const film of view.filmWarm){view.draw(k,.001,{film});await breathe();}
      tuned=true;
    }
  }
  const next=(outfit,owner)=>making=making.catch(()=>{}).then(()=>make(outfit,owner));
  // 태블릿이 앱을 떠난 사이 그림 메모리를 거둬 가면 장면을 다시 세운다. 그동안 시간은 흐르지 않고 로딩 막대가 다시 나온다.
  async function revive(){
    const mine=opts;reviving=true;loading(0);
    try{await next(worn);reviving=false;if(opts===mine){view.snap(race.kart);size='';fit();last=0;loading(1);}}
    catch{reviving=false;if(opts===mine){leave();mine.onFail();}}
  }
  // 놀이 칸의 크기가 바뀌면 화소를 다시 잡고 바로 한 장 그린다(크기를 바꾼 캔버스는 비어 있다)
  let size='';
  function fit(){
    const field=root.parentNode;if(!opts||!view||reviving||!field?.clientWidth)return;
    const now=field.clientWidth+'x'+field.clientHeight+'@'+field.getBoundingClientRect().width;if(now===size)return;
    size=now;view.resize(field.clientWidth,field.clientHeight);if(!lost)draw(.001);
  }
  const watch=window.ResizeObserver?new ResizeObserver(fit):null;
  // 놀이 칸에 자리를 잡고 장면을 만든다. 처음 한 번은 몇 초 걸린다. outfit이 바뀌었으면 owner()가 새 차림을 만드는 일을 준다.
  function open(field,outfit='',owner=null){
    if(opts){rest();opts=null;mode='';}
    sound.prepare();
    field.append(root);return next(outfit,owner);
  }
  function draw(dt){
    if(mode==='film'){const t=film-view.filmLength-READY;view.draw(race.kart,dt,{film,count:t>-4.2?t:null});}
    else if(mode==='stage')view.draw(null,dt,{stage});
    else view.draw(between(race.kart),dt,{ghostPose:ghostNow(),count:race.time<2?race.time:null});
  }

  // ---- 조작 ----
  const down=new Set(),taps=new Set(),held=name=>[...down].some(x=>x.endsWith(':'+name));
  let touch=false,side=0,keymap={}; // side: 마지막에 누른 방향
  function press(id,name){if(paused||down.has(id+':'+name))return;down.add(id+':'+name);taps.add(name);if(name==='left')side=1;if(name==='right')side=-1;if(id==='pad'&&name==='mini')taps.add('gas');}
  function release(id,name){down.delete(id+':'+name);}
  function letGo(){down.clear();taps.clear();}
  function setTouch(on){touch=on;root.classList.toggle('touch',on);}
  function rescue(){if(mode==='race'&&!paused&&race.time>0&&!race.done&&!out){resetKart(track,race.kart);view.snap(race.kart);}}
  function onKey(e){
    if(paused||e.isComposing||e.metaKey)return;const name=keymap[e.code]; // 맥의 Cmd+R 같은 단축키는 브라우저에 맡긴다
    if(mode==='film'){if(name||e.code==='Enter'||e.code==='Escape')e.preventDefault();return;}
    if(mode!=='race'||!name)return;
    e.preventDefault();
    if(name==='rescue'){if(!e.repeat)rescue();return;}
    if(touch)setTouch(false);if(!e.repeat)press(e.code,name);
  }
  function onKeyUp(e){const name=keymap[e.code];if(name)release(e.code,name);}
  function onHide(){letGo();last=0;if(document.hidden)sound.quiet();}
  function listen(on){
    const f=on?'addEventListener':'removeEventListener';document[f]('keydown',onKey);document[f]('keyup',onKeyUp);document[f]('visibilitychange',onHide);window[f]('blur',letGo);
  }
  root.addEventListener('pointerdown',e=>{if(paused)return;if(e.pointerType==='touch'&&!touch)setTouch(true);},true);
  for(const n of ['contextmenu','selectstart','dragstart'])root.addEventListener(n,e=>e.preventDefault());
  root.addEventListener('touchmove',e=>e.preventDefault(),{passive:false});
  function pad(el,name){
    const off=()=>{release('pad',name);el.classList.remove('down');};
    el.addEventListener('pointerdown',e=>{e.preventDefault();try{el.setPointerCapture(e.pointerId);}catch{}press('pad',name);el.classList.add('down');});
    for(const n of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(n,off);
  }
  pad($('drift'),'drift');pad($('boost'),'boost');pad($('quick'),'mini');pad($('turbo'),'mini');pad($('back'),'back');$('back').addEventListener('pointerdown',rescue);
  // 화면 버튼을 설정에서 고른 자리와 크기로 놓는다. x가 음수면 오른쪽 끝에서 잰 거리다.
  // 출발 부스터는 드리프트 버튼 자리에 잠깐 뜨므로 드리프트를 따라 옮긴다. 처음 자리에서처럼 화면 안쪽으로 10, 위로 5 비켜 놓는다.
  function place(layout){
    const at=(el,spot)=>{
      el.classList.toggle('kt-moved',!!spot);if(!spot)return;
      el.style.setProperty('--x',spot.x<0?'calc(var(--base)*'+-spot.x+')':'calc(100cqw - var(--base)*'+spot.x+')');
      el.style.setProperty('--y',spot.y);el.style.setProperty('--s',spot.size/100);
    };
    for(const name of ['wheel','drift','boost','quick','back'])at($(name),layout[name]);
    root.classList.toggle('free',Object.keys(layout).length>0||!opts);
    const d=layout.drift,s=d?.size/100;at(turboKey,d&&{x:d.x+(d.x<0?-10:10)*s,y:d.y+5*s,size:d.size});
  }
  // 방향은 두 칸을 한 손가락으로 미끄러지듯 오갈 수 있다.
  {
    const wheel=$('wheel'),keys=[['left',$('left')],['right',$('right')]];let finger=null;
    const aim=e=>{const r=wheel.getBoundingClientRect(),left=e.clientX<r.left+r.width/2;for(const [n,el] of keys){const on=left===(n==='left');on?press('pad',n):release('pad',n);el.classList.toggle('down',on);}};
    const off=e=>{if(e.pointerId!==finger)return;finger=null;for(const [n,el] of keys){release('pad',n);el.classList.remove('down');}};
    wheel.addEventListener('pointerdown',e=>{e.preventDefault();finger=e.pointerId;try{wheel.setPointerCapture(finger);}catch{}aim(e);});
    wheel.addEventListener('pointermove',e=>{if(e.pointerId===finger)aim(e);});
    for(const n of ['pointerup','pointercancel','lostpointercapture'])wheel.addEventListener(n,off);
  }
  function input(){
    const l=held('left')||taps.has('left'),r=held('right')||taps.has('right');
    // 왼쪽에서 오른쪽으로 빨리 옮길 때 두 키가 잠깐 겹친다. 겹치면 나중에 누른 쪽을 따른다.
    const i={steer:l&&r?side:l?1:r?-1:0,brake:held('brake'),gas:touch?!held('brake'):held('gas'),drift:held('drift')||taps.has('drift'),driftTap:taps.has('drift'),boostTap:taps.has('boost'),gasTap:taps.has('gas')};
    taps.clear();return i;
  }
  const REST={steer:0,brake:false,gas:false,drift:false,driftTap:false,boostTap:false,gasTap:false}; // 시간이 다 된 뒤: 손을 뗀 채 미끄러져 선다

  // ---- 유령 ----
  // 가장 빨랐던 판이 0.1초마다 지난 자리. 같은 자리를 지난 시각을 비교해 앞뒤 차이를 낸다.
  let trail=null,rival=null,gap='',gapAt=0;
  function ghostLine(t){
    if(!t)return null;const length=track.length,prog=[];let node=-1,p=-7;
    for(let i=0;i<t.length;i+=3){const at=locate(track,t[i],t[i+1],node);let d=at.along-((p%length)+length)%length;if(d>length/2)d-=length;if(d<-length/2)d+=length;node=at.node;p+=d;prog.push(p);}
    return {prog,i:0};
  }
  function gapNow(k){
    if(!rival||race.time<1||race.time<gapAt)return;gapAt=race.time+.15;const p=rival.prog;
    while(rival.i<p.length-1&&p[rival.i+1]<k.prog)rival.i++;
    while(rival.i>0&&p[rival.i]>k.prog)rival.i--;
    const a=p[rival.i],b=p[rival.i+1];if(b===undefined){gap='';return;}
    const d=race.time-(rival.i+clamp((k.prog-a)/Math.max(.01,b-a)))*.1;gap='유령보다 '+(d<0?'−':'+')+Math.abs(d).toFixed(2);best.classList.toggle('ahead',d<0);
  }
  function ghostNow(){
    const t=trail;if(!t||race.time<0)return null;
    const u=race.time/.1,i=Math.floor(u)*3,f=u-Math.floor(u);if(i+5>=t.length)return null;
    const dx=t[i+3]-t[i],dz=t[i+4]-t[i+1];
    return {x:t[i]+dx*f,z:t[i+1]+dz*f,a:t[i+2]+wrap(t[i+5]-t[i+2])*f,way:t[i+2],v:Math.hypot(dx,dz)*10};
  }

  // ---- 화면 판 ----
  const hudBox=$('hud'),best=$('best'),callBox=$('call'),techBox=$('tech'),linkBox=$('link'),meter=$('meter'),lean=$('lean'),needle=lean.lastElementChild,LEAN=window.KartHud.LEAN,bar=$('bar'),slots=all('slot'),minis=[$('minis'),$('quick')],turboKey=$('turbo');
  // 글자는 갈아 끼우지 않고 내용만 고친다. textContent로 매 장면 갈아 끼우면 페이지의 :has 규칙 때문에 여관 화면까지 전부 다시 계산해 크게 버벅인다.
  function write(el,text){const node=el.firstChild;if(node?.nodeType!==3)el.prepend(text);else if(node.data!==text)node.data=text;}
  const times=document.createElement('b');linkBox.append(times);
  for(const el of [best,callBox,techBox,linkBox,times])el.prepend('');
  let callTimer=0,techTimer=0,linkTimer=0;
  function call(text,small=false,ms=900){write(callBox,text);callBox.dataset.t=text;callBox.className='kt-call'+(small?' small':'');void callBox.offsetWidth;callBox.classList.add('pop');clearTimeout(callTimer);callTimer=setTimeout(()=>write(callBox,''),ms);}
  function flash(el){el.classList.remove('on');void el.offsetWidth;el.classList.add('on');}
  // 드리프트가 끝나면 이름만 잠깐 보여 준다.
  function tech(text){write(techBox,text);flash(techBox);clearTimeout(techTimer);techTimer=setTimeout(()=>techBox.classList.remove('on'),1200);}
  // 순간 부스터를 끊기지 않게 이어 쓴 횟수
  function link(n){
    write(linkBox,'연속 순간 부스터');write(times,n>2?'×'+n:'');
    flash(linkBox);clearTimeout(linkTimer);linkTimer=setTimeout(()=>linkBox.classList.remove('on'),1300);
  }
  function buzz(ms){if(touch)try{navigator.vibrate?.(ms);}catch{}}
  // 작은 지도: 길은 한 번만 그리고 표식은 자리만 옮긴다
  const box=track.nodes.reduce((b,p)=>[Math.min(b[0],p.x),Math.min(b[1],p.z),Math.max(b[2],p.x),Math.max(b[3],p.z)],[1e9,1e9,-1e9,-1e9]);
  const mapScale=Math.min(264/(box[2]-box[0]),176/(box[3]-box[1])),onMap=p=>[280-(p.x-box[0])*mapScale,192-(p.z-box[1])*mapScale];
  {const g=$('map-line').getContext('2d');g.scale(2,2);g.lineJoin='round';
    for(const [w,c] of [[23,'#231d2b'],[14,'#fff8ec']]){g.lineWidth=w;g.strokeStyle=c;g.beginPath();track.nodes.forEach(p=>g.lineTo(...onMap(p)));g.closePath();g.stroke();}
    const [x,y]=onMap(track.nodes[0]);for(let r=0;r<6;r++)for(let c=0;c<2;c++){g.fillStyle=(r+c)%2?'#231d2b':'#fff';g.fillRect(x-4+c*4,y-12+r*4,4,4);}}
  function mark(el,p,turn=0){if(el.hidden===!!p)el.hidden=!p;if(!p)return;const [x,y]=onMap(p);el.style.transform=`translate(calc(var(--mw)*${(x/296).toFixed(4)}),calc(var(--mw)*${(y/296).toFixed(4)})) rotate(${turn.toFixed(2)}rad)`;}
  // 숫자 칸 너비를 고정해 글자가 흔들리지 않게 하고, 바뀐 칸만 고친다
  function digits(el,text){while(el.children.length<Math.max(text.length,5))el.append(document.createElement('i'));for(let i=0;i<el.children.length;i++){const c=text[i]||'',b=el.children[i],off=c?'':'none';if(b.style.display!==off)b.style.display=off;if(b.textContent!==c){write(b,c);const kind=c==='.'?'kt-point':'';if(b.className!==kind)b.className=kind;}}}
  // 출발 부스터: 출발 1초 전에 한 번 켜지고, 출발하는 순간 테두리가 다 찬다. 그동안 다른 버튼은 비켜 둔다.
  function turbo(){
    const t=race.time,show=t>-TUNE.startCue&&t<TUNE.startWindow&&!(race.kart.start>0)&&!race.done;if(turboKey.hidden===show){turboKey.hidden=!show;release('pad','mini');turboKey.classList.remove('down');}
    root.classList.toggle('count',t<0||show);if(!show)return;
    turboKey.style.setProperty('--t',clamp(1+t/TUNE.startCue)*100);turboKey.classList.toggle('early',race.early);turboKey.classList.toggle('hot',!race.early&&t>-TUNE.startWindow);
  }
  let count=9;
  // 값이 바뀐 때만 화면에 쓴다
  const wrote=new Map(),set=(el,key,v)=>{let m=wrote.get(el);if(!m)wrote.set(el,m={});if(m[key]!==v){m[key]=v;key[0]==='-'?el.style.setProperty(key,v):el.style[key]=v;}};
  function hud(k){
    digits($('time'),(out?opts.limit:race.done?race.total/100:clamp(race.time,0,opts.limit)).toFixed(2));
    const kmh=Math.abs(k.v)*TUNE.kmh,big=k.boost>0||k.start>0;digits($('kmh'),Math.round(kmh)+'');
    set($('lit'),'strokeDasharray',(Math.round(clamp(kmh/290)*20)*5).toFixed(1)+' 200');meter.classList.toggle('boost',big);meter.classList.toggle('quick',!big&&k.mini>0);
    set($('gauge'),'transform','scaleX('+(k.gauge/100).toFixed(3)+')');set($('fresh'),'transform','scaleX('+((k.gauge-k.charge)/100).toFixed(3)+')');bar.classList.toggle('full',k.gauge>=100);$('idle').classList.toggle('on',!!k.idle);
    slots.forEach((s,i)=>s.classList.toggle('on',i%2<k.slots));$('drift').classList.toggle('on',k.drifting&&!k.off);
    // 각도 눈금: 미끄러지는 동안 카트 바깥쪽에 뜬다. 손을 떼고도 이어지는 동안(끌기)은 테두리가 금색이다.
    const sliding=k.drifting&&k.driftTime>.05;lean.classList.toggle('on',sliding);
    if(sliding){
      const deg=clamp(k.slip*k.driftDir*180/Math.PI,0,LEAN.end);lean.classList.toggle('left',k.driftDir<0);lean.classList.toggle('go',k.drag>0);
      lean.classList.toggle('gold',deg>=LEAN.line&&deg<LEAN.deep);lean.classList.toggle('red',deg>=LEAN.deep);set(needle,'transform','rotate('+(LEAN.turn-LEAN.turn*2*deg/LEAN.end).toFixed(1)+'deg)');
    }
    // 부스터 중에는 번개만 켜 두어 남아 있음을 알리고, 부스터가 끝나 쓸 수 있을 때 테두리까지 켠다.
    const ready=k.minis>0&&!big;for(const el of minis){el.classList.toggle('on',ready);el.classList.toggle('keep',k.minis>0&&big);set(el,'--t',ready?clamp(k.window/TUNE.miniWindow).toFixed(2):'0');const twice=k.minis>1?'×2':'';write(el.lastElementChild,twice);}
    turbo();gapNow(k);if(gap)write(best,gap);mark($('ghost'),ghostNow());mark($('me'),k,-k.way);
    set($('rush'),'opacity',calm?'0':big?'.55':k.mini>0?'.35':'0');
    const n=race.time<0?Math.ceil(-race.time):0;if(n!==count){count=n;if(n&&n<=3)sound.cue('count');}
    if($('wrong').hidden===!!k.wrongWay)$('wrong').hidden=!k.wrongWay;
  }

  // ---- 달리는 중에 일어난 일 ----
  const EVENTS={
    techCut(){tech('커팅');},techFull(){tech('숏풀');},techClean(){tech('최적화');},techDrift(){tech('드리프트');},techFlip(){tech('역방향');},techDrag(){tech('끌기');},techDrags(){tech('연속 끌기');},techMore(){tech('커팅 게이지');},
    drift(){buzz(12);},flip(){buzz([14,30,14]);},double(){buzz(12);},
    drag(){buzz(9);},window(){buzz(9);},boost(){buzz(35);},cut(){buzz(16);},
    lose(){EVENTS.hit();},start(){buzz(35);},link(){link(race.kart.links);},
    full(){if(!calm)bar.animate?.([{filter:'brightness(2.4)'},{filter:'none'}],260);},
    hit(){const j=race.kart.jolt??.6;buzz(20+60*j);},
    lap(){
      const n=race.lapTimes.length+1;if(!rival)write(best,'지난 바퀴 '+race.lapTimes.at(-1).toFixed(2));
      call(n===LAPS?'마지막 바퀴!':n+'바퀴째',true,1500);opts.onLap(n);
    },
    finish
  };
  // 완주하면 자동으로 달리게 두고, 먹색 막이 훑고 지나가는 사이에 축하 무대로 바꾼다
  let stage='',tally=null,ready=0;
  function finish(){
    robot=newPilot(0);letGo();const isBest=!!opts.onFinish(race.total,race.trail);
    call('완주!',false,1300);
    const open=()=>{
      mode='stage';stage=isBest?'best':'result';ready=0;hudBox.hidden=true;$('rush').style.opacity=0;sound.close();
      const end=$('end'),title=end.firstElementChild;title.textContent=title.dataset.t=isBest?'새 기록!':'완주!';end.classList.toggle('best',isBest);end.hidden=false;tally={at:0,tick:0,best:isBest};climb(0);
    };
    if(calm)later(1500,open);else later(1080,()=>{$('wipe').className='kt-wipe shut';sound.cue('swipe');later(420,open);});
  }
  // 완주 시간은 0에서 빠르게 올라가 멈춘다
  function climb(dt){
    if(!tally)return;const q=tally,t=q.at+=dt,u=calm?1:clamp((t-.55)/.85);digits($('total').firstElementChild,sec(Math.round(race.total*(1-(1-u)**3))));
    if(u>0&&u<1&&t>q.tick){q.tick=t+.06;sound.cue('tick',{at:u});}
    if(u<1)return;tally=null;if(calm)return;sound.cue('stamp');buzz(25);
    if(q.best)sound.cue('best',{},.09);
  }

  // ---- 한 판 ----
  // film: 시작 애니메이션을 트는지, touch: 화면 버튼으로 시작하는지, ghost: 유령의 발자취, limit: 제한 시간(초)
  // onTime(초): 매 장면, onLap(몇 바퀴째), onFinish(1/100초, 발자취)→새 기록인지, onFail: 장면을 다시 세우지 못했을 때
  function start(field,options){
    rest();driveInput=REST;opts=options;keymap=keys();place(pads());out=false;paused=false;robot=null;race=newRace(track,LAPS,false);trail=opts.ghost||null;rival=ghostLine(trail);gap='';gapAt=0;count=9;last=left=span=frames=film=0;checks=3;asked=0;before={};tally=null;letGo();setTouch(!!opts.touch);
    write(best,'');write(callBox,'');best.classList.remove('ahead');techBox.classList.remove('on');linkBox.classList.remove('on');$('end').hidden=true;$('wipe').className='kt-wipe';$('rush').style.opacity=0;
    const show=opts.film&&!calm;mode=show?'film':'race';hudBox.hidden=show;
    field.append(canvas,root);size='';view.clear();view.snap(race.kart);
    fit();loading(1);
    if(!show){hud(race.kart);view.check(true);}watch?.observe(field);listen(true);raf=requestAnimationFrame(frame);
  }
  // 시작 애니메이션이 끝나면 신호등으로 넘어간다
  function roll(){if(mode!=='film')return;mode='race';view.check(true);race.time=-READY;hudBox.hidden=false;hudBox.animate?.([{opacity:0},{opacity:1}],350);letGo();}
  function rest(){cancelAnimationFrame(raf);timers.forEach(clearTimeout);timers=[];for(const t of [callTimer,techTimer,linkTimer])clearTimeout(t);watch?.disconnect();listen(false);sound.close();}
  function leave(){if(!opts)return;rest();canvas.remove();root.remove();opts=null;mode='';onLeave();}

  // ---- 매 장면 ----
  let last=0,left=0,span=0,frames=0,checks=3,before={};
  // 규칙은 1초에 120번 계산하고, 화면에는 앞뒤 계산 사이의 위치를 그려 떨림을 없앤다.
  function between(k){
    if(before.k!==k||Math.hypot(k.x-before.x,k.z-before.z)>3)return k;
    const t=left/STEP,o=Object.create(k);
    for(const n of ['x','z'])o[n]=before[n]+(k[n]-before[n])*t;
    for(const n of ['a','way'])o[n]=before[n]+wrap(k[n]-before[n])*t;
    o.slip=wrap(o.a-o.way);return o;
  }
  let driveInput=REST;
  function go(dt){
    // 누른 순간은 계산이 실제로 도는 프레임에서만 꺼내 쓴다. 화면이 120Hz보다 빠르면 계산 없는 프레임이 있어, 미리 꺼내면 사라진다.
    left+=dt;let first=null;
    while(left>=STEP){
      left-=STEP;if(left<STEP){const k=race.kart;before={k,x:k.x,z:k.z,a:k.a,way:k.way};}
      let i=out?REST:first||input();
      if(robot&&!out){i=pilot(track,race.kart,robot);if(race.time<0)i.gasTap=race.time>-.1;}
      driveInput=i;stepRace(race,i,STEP);first={...i,driftTap:false,boostTap:false,gasTap:false};
      for(const e of race.kart.events.splice(0))if(!out){
        if(!e.startsWith('tech'))sound.cue(e,race.kart);
        EVENTS[e]?.();
      }
    }
  }
  // 90장마다 속도를 본다. 1초에 51장이 안 나오거나 다섯 장 넘게 빠뜨리면 그리기가 느린 탓인지 재 보게 한다(한 판에 세 번까지).
  // 재 보니 그리기 탓이 아니면(화면이 30장으로 묶인 기기 따위) 그 판에는 더 재지 않는다.
  const gaps=new Float32Array(90);let asked=0;
  function pace(dt){
    gaps[frames]=dt;span+=dt;if(++frames<90)return;gaps.sort();
    const usual=gaps[45],slow=span/frames>.0195||gaps[84]>usual*1.5;span=frames=0;if(!slow||checks<=0)return;
    const {sharp,shadow}=view.info(),now=sharp+(shadow?1:0);if(now===asked){checks=0;return;}asked=now;checks--;view.check();
  }
  function frame(now){
    raf=requestAnimationFrame(frame);
    if(!root.isConnected){leave();return;} // 결과 창에서 다른 화면으로 넘어갔다
    const dt=last?clamp((now-last)/1000,0,.1):0;last=now;
    if(paused||hold()||!dt||reviving)return;
    if(lost){sound.close();revive();return;}
    if(mode==='film'){
      const was=film,hit=t=>was<t&&film>=t;film+=dt;if(hit(view.blowAt)){sound.cue('swipe');buzz(25);}if(hit(view.diveAt))sound.cue('swipe');
      if(film>=view.filmLength)roll();opts.onTime(0);
    }else if(mode==='race'){
      go(dt);hud(race.kart);if(!race.done&&!out){sound.run(race.kart,driveInput,race.time);opts.onTime(Math.max(0,race.time));}
      pace(dt);
    }else climb(dt);
    if(!opts)return;draw(dt);
    if(mode==='stage'&&$('wipe').classList.contains('shut')&&++ready>2)$('wipe').className='kt-wipe open';
  }
  const speaker=$('sound');
  function paintSound(){speaker.classList.toggle('off',muted);speaker.setAttribute('aria-label',muted?'소리 켜기':'소리 끄기');}
  speaker.addEventListener('click',()=>{if(paused)return;muted=!muted;paintSound();if(muted)sound.quiet();});paintSound();
  function pause(){paused=true;letGo();for(const el of root.querySelectorAll('.down'))el.classList.remove('down');sound.close();}
  return {open,start,pause,silence:sound.close,
    // 설정에서 버튼 자리를 고르는 동안 달리는 화면의 판만 세워 둔다. 장면은 만들지 않는다.
    board(field){const k=newRace(track,LAPS,false).kart;setTouch(true);digits($('time'),'0.00');digits($('kmh'),'0');mark($('me'),k,-k.way);hudBox.hidden=false;field.append(root);},
    place,
    // 이 차림으로 바로 달릴 수 있는지. 그러면 로딩 막대가 필요 없다
    ready:outfit=>!!view&&!lost&&warm&&tuned&&worn===outfit,
    useTouch(on){setTouch(on);},
    resume(){paused=false;last=0;letGo();},
    // 제한 시간이 다 됐다. 손을 뗀 채 미끄러져 선다
    timeUp(){out=true;letGo();sound.cue('timeout');},
    // 달리던 중이면 그 자리에 멈춘다. 장면은 결과 창 뒤에 남아 있다가 놀이 칸이 사라질 때 치운다
    stop(){if(out)sound.close();else if(!race?.done)pause();},
    destroy(){dead=true;leave();sound.close();try{view?.destroy();}catch{}view=null;},
    // 시험용: 자동으로 달린다(skill 0~1). null이면 다시 손으로
    robot(skill=1){robot=skill===null?null:newPilot(skill);},
    get state(){return {mode,race,paused,out,touch,film,view};}
  };
};
})(window.Race);
