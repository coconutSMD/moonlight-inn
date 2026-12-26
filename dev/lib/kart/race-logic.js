// 카트 주행 규칙과 트랙. 화면을 쓰지 않으므로 Node에서도 시험할 수 있다.
// 방향: 앞 = (sin a, cos a). 왼쪽으로 돌면 a가 커진다. steer는 왼쪽 +1, 오른쪽 -1.
(function(root){
'use strict';
const TAU=Math.PI*2;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
const wrap=a=>{a=(a+Math.PI)%TAU;return (a<0?a+TAU:a)-Math.PI;};

// ---- 바꿔 가며 손맛을 맞추는 값 ----
const TUNE={
  half:8.5,        // 길 폭의 절반(m)
  verge:4,         // 길 밖 풀밭 폭. 그 바깥은 울타리
  topSpeed:44,     // 평소 최고 속도(m/s)
  accel:19,brake:40,slideBrake:24,coast:.72,       // coast: 부스터가 끝난 뒤 최고 속도로 돌아가는 빠르기
  boostSpeed:59,boostAccel:52,boostTime:3,boostPunch:5,  // 부스터. punch는 켜는 순간 바로 더하는 속도
  miniSpeed:50,miniAccel:28,miniTime:.4,miniPunch:1.5,   // 순간 부스터. 새 최고 속도가 아니라 드리프트로 잃은 속도를 되찾는 힘(영상: 불꽃 0.4초)
  miniMax:2,miniWindow:.8,tapBuffer:.16,         // 쌓이는 개수, 사라지기까지 초, 조금 일찍 눌러도 받아 주는 초
  linkPunch:2,linkPush:1.6,linkSpeed:54,linkTime:1.5,      // 연속 순간 부스터: 바로 이어 쓴 두 번째의 힘과 속도, 이만큼 안에 다시 쓰면 이어진 것으로 센다
  startTime:1.4,startAccel:32,startWindow:.28,startCue:1,                 // 출발 부스터와 누르는 타이밍
  turnSlow:2.1,turnFast:.98,spinGrip:11,          // 일반 회전과 그 회전이 붙는 빠르기
  steerIn:14,steerOut:22,                        // 핸들이 꺾이는 빠르기와 풀리는 빠르기
  // 드리프트는 힘으로 움직인다. 누르는 순간 뒷바퀴가 미끄러지며 차체가 돌고, 차는 관성으로 가던 쪽으로 계속 미끄러진다.
  tire:200,gripHold:.22,gripFree:.4,gripCut:.5,   // 타이어가 옆으로 버티는 힘과, 드리프트 키를 누를 때/뗐을 때/커팅할 때 남는 비율
  keepDrift:.8,keepGrip:.75,                     // 옆 미끄럼이 사라질 때 앞으로 돌려받는 속도의 비율
  slideLow:30,                                   // 이보다 느려도 이 속도에서처럼 미끄러진다. 느릴 때 드리프트가 안 먹지 않게
  escape:1.25,driftMinSpeed:15,                  // 드리프트 키를 뗀 뒤 코가 향한 쪽으로 빠져나가는 힘
  kick:11,kickTime:.17,                          // 거는 순간 차체를 돌리는 힘(rad/s²)과 시간
  spinHold:6.2,spinIn:3.3,spinBack:7,spinFlip:14,dampHold:2.2,dampFree:2.5,  // 드리프트 중에 방향키가 차체를 돌리는 힘과 회전이 잦아드는 빠르기
  deepHold:1.02,deepFree:.93,deepPush:30,       // 이 각도보다 깊어지면 버텨 준다
  catchAngle:.13,cutAngle:.07,catchTime:.2,dampLoose:3.5, // 코와 가는 방향이 이만큼 맞으면 드리프트가 끝나고, 이 시간에 걸쳐 타이어가 다시 길을 움켜쥔다
  letGo:.22,letTurn:.16,holdIn:.2,holdOver:.3,holdEase:1, // 드리프트 버튼을 떼면 이 시간에 걸쳐 바퀴가 길을 다시 움켜쥔다. 차는 코가 향한 쪽으로 빠져나가고, 다 맞으면 드리프트가 끝난다. hold…는 누르고 있는 드리프트가 자리를 잡으며 덜 밀리게 되는 때와 정도
  shortHold:.17,shortTime:.62,shortAngle:.3,shallow:.17,      // 이보다 짧거나 얕으면 숏 드리프트
  cutRamp:.3,cutSpring:13,cutDamp:.8,cutHard:60,kickBack:28,spinMax:5.8,       // 커팅: 처음에는 그대로 미끄러지다가 이 시간에 걸쳐 힘이 붙으며, 가던 방향에 맞춰 묵직하게 돌아와 선다. 출렁이는 정도와 힘의 한계
  easyTime:.9,easyGrip:2.4,easyKeep:.97,easyDeep:.55,easyKick:.35,         // 더블 드리프트: 이 시간 동안 덜 밀리고 속도를 덜 잃는다(이용자 공략: 유턴에서 한 번이면 150~160, 더블이면 180~190km/h)
  bleedRate:26,
  cutPass:.38,flipHold:.5,cutShallow:.3,cutLeast:.55,flipAngle:.1,flipGain:35,flipRest:2.5,flipLoss:.08,flipCutLoss:.035,   // 역방향 게이지: 커팅 키를 이만큼 계속 누르면 반대쪽으로 돌기 시작함, 이만큼 누르면 넘어감(이보다 얕게 기울었을 때는 그만큼 빨리, 그래도 이 비율은 기다림), 넘어간 것으로 보는 각도, 바로 채워 주는 양(%), 다시 채워 주기까지 초, 잃는 속도
  cutEarly:.14,cutLate:.24,cutTurn:.12,cutSkew:.16,antiLate:.1,twiceWait:.06,                      // 커팅 키 순서가 어긋나도 받아 주는 초(드리프트 키가 먼저 / 드리프트가 막 끝난 뒤)
  // 커팅 뒤에도 반대 방향키를 carryHold초 넘게 누르고 있으면 반대쪽 드리프트로 이어진다(영상: .48초까지는 바로 서고 .52초부터는 모두 넘어감).
  // 부스터로 swiftOff초 넘게 끌던 중에 하면 서지 않고 단번에 넘어간다(영상 9번 중 9번, 약 .3초).
  swiftOff:.45,swiftOver:.2,swiftRamp:.22,swiftPush:30,swiftAngle:.2,flipKick:.08,carryHold:.53,carryKick:.2,cutBack:.12,cutCalm:2,
  // 끌기: 차가 dragAngle(38도)보다 깊게 꺾이면 버튼을 떼도 미끄러짐이 이어진다. 영상에서는 54도쯤인데, 우리 카트는 가장 깊이 꺾이는 각이 영상의 0.7배라 같은 비율로 줄였다.
  // 뗀 순간에 조금 못 미쳐도 돌던 힘으로 dragReach초 안에 넘을 기세면 기다려 준다. dragHold초보다 짧게 톡 누른 드리프트는 어떤 길에서도 이어지지 않는다.
  // 기준을 넘은 만큼 오래 이어지고(dragSpan만큼 더 깊으면 dragRest초), 같은 방향키를 누르고 있으면 dragMore초까지 더 이어진 뒤 dragFade초에 걸쳐 저절로 풀린다. 끝없이 이어지지 않는다.
  dragAngle:.66,dragReach:.15,dragHold:.25,dragSpeed:15,dragRest:.4,dragSpan:.17,dragMore:.15,dragFade:.5,dragDeep:.9,dragDamp:2.4,dragTurn:.9,dragFollow:.88,dragKeep:1,dragPush:1.6,dragTop:1.12, // dragTop: 부스터로 깊게 끌 때 줄어드는 최고 속도를 메워 준다(영상: 40~60도에서 속도가 다시 붙는다). Keep과 Push는 부스터 중에 뗀 드리프트가 속도를 덜 잃게 한다(얕아도 같다)
  dragKick:.6,                                   // 끌던 중에 같은 방향으로 드리프트를 한 번 더 누르면(연속 끌기) 차체를 돌리는 힘이 처음 걸 때의 이만큼 다시 들어온다
  settle:.32,settleLow:.25,                      // 드리프트가 끝난 직후 반대 방향키가 덜 먹는 초와 정도. 남은 손가락 때문에 차가 튀지 않게
  driftEarly:.1,                                 // 드리프트 키를 톡 먼저 누르고 방향키가 조금 늦어도 받아 주는 초
  long:1.4,wide:1.15,round:1.25,heft:1.2,                   // 벽에 닿는 차체의 절반 길이와 폭(바퀴 끝까지), 도는 데 드는 무게
  wallHard:5,wallBreak:12,bounce:.3,rub:.3,     // 이보다 세게 닿으면 부딪힌 것, 이보다 세면 드리프트가 풀림, 튕기는 정도, 벽에 긁혀 잃는 속도
  wallSpin:.2,wallPush:1.2,wallTurn:3.4,daze:.55,dazeGrip:.55,stuckTurn:2.4, // 부딪힌 뒤 차체가 도는 정도와 비틀거리는 시간
  gauge:66,gaugeSpeed:1.5,gaugeFull:.32,slots:2, // 게이지가 1초에 차는 양(영상: 끝까지 일정하고, 빠를수록 많이 찬다)
  autoGauge:4.5,autoSpeed:24,                    // 자동 게이지: 드리프트도 부스터도 안 쓰고 이 속도(110km/h) 넘게 달리면 1초에 차는 양
  cutLoss:4.35,cutThin:.62,cutDeep:1,cutSoon:.3,// 커팅이 너무 깊거나 성급하면 잃는 속도(계기판 약 20km/h)와 그 기준
  shortFull:.5,shortFullRate:1.6,shortFullLate:1,                // 숏 드리프트 뒤 이 초 안에 새로 드리프트하면(숏풀) 게이지가 이만큼 빨리 찬다
  thinMax:.5,dragBoost:1.08,glideBoost:.06,glideTime:1.2,   // 부스터 중에 드리프트 키를 떼고 얇게 끌면(톡톡이) 최고 속도가 오르고, 이어 가면(고속 끌기) 더 오른다
  kmh:4.6          // 계기판에 보여 줄 배율
};

// ---- 트랙 ----
const POINTS=[[-70,0],[10,0],[90,-2],[146,14],[168,62],[140,104],[92,106],[58,132],[66,178],[40,218],[-10,222],[-40,190],[-30,146],[-44,104],[-84,92],[-118,116],[-160,110],[-184,66],[-164,20],[-122,2]];
function spline(p,q,r,s,t){
  const f=i=>.5*(2*q[i]+(r[i]-p[i])*t+(2*p[i]-5*q[i]+4*r[i]-s[i])*t*t+(3*q[i]-p[i]-3*r[i]+s[i])*t*t*t);
  return [f(0),f(1)];
}
function buildTrack(points=POINTS,gap=2){
  const n=points.length,raw=[];
  for(let i=0;i<n;i++)for(let j=0;j<60;j++)raw.push(spline(points[(i+n-1)%n],points[i],points[(i+1)%n],points[(i+2)%n],j/60));
  raw.push(raw[0]);
  const len=[0];for(let i=1;i<raw.length;i++)len.push(len[i-1]+Math.hypot(raw[i][0]-raw[i-1][0],raw[i][1]-raw[i-1][1]));
  const total=len.at(-1),count=Math.round(total/gap),step=total/count,nodes=[];
  for(let i=0,j=1;i<count;i++){
    const at=i*step;while(len[j]<at)j++;
    const t=(at-len[j-1])/(len[j]-len[j-1]);
    nodes.push({x:raw[j-1][0]+(raw[j][0]-raw[j-1][0])*t,z:raw[j-1][1]+(raw[j][1]-raw[j-1][1])*t});
  }
  // 출발선은 여관 앞 직선 위. 첫 점에서 60m 지난 곳을 0으로 삼는다.
  const shift=Math.round(60/step),list=nodes.map((_,i)=>nodes[(i+shift)%count]);
  list.forEach((p,i)=>{const a=list[(i+count-1)%count],b=list[(i+1)%count];p.a=Math.atan2(b.x-a.x,b.z-a.z);});
  list.forEach((p,i)=>{p.k=wrap(list[(i+2)%count].a-list[(i+count-2)%count].a)/(4*step);});
  return {nodes:list,count,step,length:total};
}
// 가장 가까운 길 위치. along은 출발선부터의 거리, side는 길 가운데에서 왼쪽으로 벗어난 거리.
function locate(track,x,z,near=-1){
  const {nodes,count,step}=track;let best=1e9,at=0;
  const from=near<0?0:near-14,to=near<0?count:near+15;
  for(let i=from;i<to;i++){const j=(i+count)%count,p=nodes[j],d=(p.x-x)**2+(p.z-z)**2;if(d<best){best=d;at=j;}}
  const p=nodes[at],dx=x-p.x,dz=z-p.z,sin=Math.sin(p.a),cos=Math.cos(p.a);
  const f=clamp(dx*sin+dz*cos,-step,step);
  const next=nodes[(at+(f>=0?1:count-1))%count],a=p.a+wrap(next.a-p.a)*Math.abs(f)/step;
  return {node:at,along:at*step+f,side:dx*cos-dz*sin,a};
}
function pointAt(track,along,side=0){
  const {nodes,count,step,length}=track,u=(((along%length)+length)%length)/step,i=Math.floor(u)%count,t=u-Math.floor(u);
  const p=nodes[i],q=nodes[(i+1)%count],a=p.a+wrap(q.a-p.a)*t;
  return {x:p.x+(q.x-p.x)*t+Math.cos(a)*side,z:p.z+(q.z-p.z)*t-Math.sin(a)*side,a,k:p.k};
}

// ---- 카트 ----
function newKart(track,along=-7){
  const p=pointAt(track,along),at=locate(track,p.x,p.z);
  return {x:p.x,z:p.z,a:p.a,way:p.a,v:0,slip:0,node:at.node,side:0,trackA:p.a,prog:along,
    drifting:false,driftDir:0,driftTime:0,driftPeak:0,held:0,kick:0,spin:0,grip:1,bleed:0,easy:0,drag:0,drags:0,dragMore:0,ease:0,swing:0,daze:0,stuck:0,jolt:0,joltSide:1,cut:false,cutTime:0,cutPart:1,locked:false,wait:0,push:0,loose:0,off:0,swift:false,carry:0,carryDir:0,early:0,anti:0,back:0,brief:false,still:0,earned:false,flip:false,flipRest:0,gain:0,lost:0,
    gauge:0,charge:0,slots:0,boost:0,mini:0,minis:0,start:0,window:0,tap:0,link:0,links:0,dtap:0,twice:0,settle:0,ended:0,follow:0,after:false,over:false,rate:1,glide:0,driftV:0,auto:false,
    hit:0,offroad:false,idle:false,wrongWay:false,astray:0,steer:0,events:[]};
}
// 순간 부스터 n개를 쌓는다. 잠깐 안에 쓰지 않으면 사라진다.
function stack(k,n){k.minis=Math.min(TUNE.miniMax,k.minis+n);k.window=TUNE.miniWindow;k.events.push('window');}
function fireMini(k){
  // 앞의 것이 나가는 중에 이어 쓰면 기다리지 않고 바로 더 세게 밀어 주고, 남은 시간도 합쳐진다.
  k.over=k.mini>0;k.minis--;k.tap=0;k.window=k.minis?TUNE.miniWindow:0;k.mini=Math.min(TUNE.miniTime*2,k.mini+TUNE.miniTime);
  if(k.v<(k.over?TUNE.linkSpeed:TUNE.miniSpeed))k.v+=k.over?TUNE.linkPunch:TUNE.miniPunch;
  k.links=k.link>0?k.links+1:1;k.link=TUNE.linkTime;k.events.push('mini');if(k.links>1)k.events.push('link');
}
function fill(k,n){n=Math.min(n,100-k.gauge);if(n>0){k.gauge+=n;k.charge+=n;k.gain+=n;}}
// 게이지가 다 찼으면 부스터 한 칸으로 바꾼다. 넘친 양은 남지 않는다.
function bank(k){if(k.gauge>=100&&k.slots<TUNE.slots){k.slots++;k.gauge=k.charge=0;k.events.push('full');return true;}return false;}
// 드리프트를 시작한다. kick은 차체를 돌리는 힘이 이어지는 시간.
function beginDrift(k,dir,kick){
  k.drifting=true;k.cut=k.flip=false;k.driftDir=dir;k.driftV=k.v;k.kick=kick;k.driftTime=k.driftPeak=k.charge=k.gain=k.held=k.dtap=k.twice=k.early=k.easy=k.anti=k.back=k.still=k.loose=k.off=k.carry=k.drag=k.drags=k.dragMore=k.ease=k.swing=0;k.swift=false;
}
// 드리프트를 끝내지 않고 반대쪽 드리프트로 넘긴다(역방향).
function flipOver(k,dir,kick,loss){
  const v=k.driftV;if(!(k.boost>0||k.start>0))k.minis=k.window=0;if(!k.flipRest)fill(k,TUNE.flipGain);const charge=bank(k)?0:k.charge;
  k.rate=1;beginDrift(k,dir,kick);k.driftV=v;k.charge=charge;k.bleed+=k.v*loss;k.flip=true;k.flipRest=TUNE.flipRest;k.events.push('flip');
}
function endDrift(k,n){
  // 잘 된 드리프트의 이름을 알려 준다
  k.lost=Math.max(0,k.driftV-k.v);
  const name=k.flip?'techFlip':n===2?'techCut':k.rate>1?k.after?'techMore':'techFull':k.drags>1?'techDrags':k.drags?'techDrag':k.v>k.driftV*.9?'techClean':'techDrift';
  // 역방향으로 넘어온 드리프트는 이미 길게 이어진 것이다. 얕더라도 오래 끌었으면 드리프트로 쳐 준다.
  const long=k.flip||k.held>TUNE.shortHold||k.driftTime>TUNE.shortTime,deep=k.driftPeak>TUNE.shortAngle||k.driftPeak>TUNE.shallow&&k.driftTime>TUNE.shortTime;
  k.earned=!!n&&long&&deep&&k.v>12;
  k.drifting=k.cut=k.flip=false;k.kick=k.easy=0;if(n!==1)k.grip=0;k.charge=0;k.settle=TUNE.settle;k.ended=n===1?TUNE.cutLate:0;
  if(k.earned){stack(k,n);k.events.push(name);}
  // 게이지를 다 채우고 끝낸 드리프트나 짧게 끊은 드리프트 뒤에 곧바로 다시 걸면 게이지가 더 빨리 찬다(커팅 게이지, 숏풀)
  const filled=bank(k);if(n&&(filled||!k.earned)){k.follow=TUNE.shortFull;k.after=filled;}
}
// input: steer, gas, brake, drift(누르는 동안), driftTap·boostTap·gasTap(막 누른 순간)
function stepKart(track,k,input,dt){
  const T=TUNE;
  const easing=Math.abs(input.steer)<Math.abs(k.steer)||input.steer*k.steer<0;
  k.steer+=clamp(input.steer-k.steer,-(easing?T.steerOut:T.steerIn)*dt,(easing?T.steerOut:T.steerIn)*dt);
  const saved=k.boost>0||k.start>0?k.window:0;
  for(const key of ['boost','mini','start','window','hit','tap','dtap','settle','ended','follow','early','flipRest','easy','daze','anti','link'])k[key]=Math.max(0,k[key]-dt);
  // 순간 부스터는 드리프트가 끝난 직후 잠깐만 쓸 수 있고, 부스터 중에는 못 쓴다. 그래서 부스터 중에는 남은 시간이 멈추고, 부스터가 끝나면 그때부터 다시 줄어든다.
  // 커팅으로 2개가 생겼을 때만, 첫 번째가 나가는 동안 두 번째가 남아 있는다.
  const boosting=k.boost>0||k.start>0;if(!boosting&&k.mini>0&&k.minis)k.window=T.miniWindow;
  if(saved&&k.minis){k.window=saved;if(!boosting)k.events.push('window');}
  if(!k.window)k.minis=0;
  if(!input.drift)k.locked=false;
  if(input.gasTap)k.tap=T.tapBuffer;
  if(input.driftTap){k.dtap=T.cutEarly;k.early=k.drifting?0:T.driftEarly;}
  if(input.boostTap&&k.slots>0&&k.boost<=.15){k.slots--;k.boost=T.boostTime;k.mini=k.links=k.link=0;if(k.v<T.boostSpeed)k.v+=T.boostPunch;k.events.push('boost');}
  if(input.brake&&boosting)k.boost=k.start=0;// 부스터 중에 브레이크를 밟으면 부스터가 꺼진다
  if(!(k.boost>0||k.start>0)&&k.minis>0&&(k.tap>0||k.auto&&k.mini<=T.miniTime-.15&&!k.drifting))fireMini(k);
  // ---- 드리프트 걸기와 커팅 ----
  // 방향을 꺾으면서 드리프트를 누른다. 커팅에 쓴 누름은 뗄 때까지 다시 쓰지 않는다.
  const against=input.steer*k.driftDir<-.3,along=input.steer*k.driftDir>.3,ahead=k.v*Math.cos(k.slip),reeling=k.hit>0&&k.daze>0;
  if(k.drifting&&against)k.anti=T.antiLate;
  k.push=against?k.push+dt:0;// 반대 방향키를 누르고 있은 시간
  if(k.locked&&k.wait>0&&against&&(k.wait-=dt)<=0)k.locked=false;// 톡 떼지 않고 계속 누르고 있으면 반대쪽 새 드리프트로 이어 간다
  if(!k.drifting&&input.driftTap&&k.ended>0&&k.earned&&against&&k.push<T.cutSkew){
    // 막 누른 반대 방향키가 먼저 드리프트를 끝내 버린 뒤에 드리프트 키가 따라온 커팅. 반대키를 진작부터 누르고 있었다면 커팅이 아니라 반대쪽 새 드리프트다.
    k.locked=true;k.wait=T.cutTurn;k.ended=k.dtap=k.early=0;k.events.push('cut');if(k.minis)stack(k,1);
  }else if(!k.drifting&&(input.drift&&!k.locked||k.early>0)&&Math.abs(input.steer)>.3&&ahead>T.driftMinSpeed&&!reeling){
    k.rate=k.follow>0?T.shortFullRate:1;k.follow=0;beginDrift(k,Math.sign(input.steer),T.kickTime);k.events.push('drift');
  }else if(k.drifting&&k.dtap>0){
    // 같은 방향으로 한 번 더 = 더블 드리프트, 반대 방향으로 누름 = 커팅. 커팅은 차체를 반대로 튕겨 주는 힘이고, 그 뒤는 관성으로 이어진다.
    if(input.driftTap&&k.driftTime>.1&&along){k.twice=T.twiceWait;k.brief=k.held<=T.shortHold;}
    // 반대 방향키를 아주 짧게 치고 뗀 뒤에 드리프트 키가 따라와도 커팅으로 받는다.
    if((against||k.anti>0&&!along)&&k.driftTime>.1&&!k.cut){k.cut=true;k.swift=k.boost>0&&k.off>T.swiftOff;k.carry=k.swift?0:1e-6;k.carryDir=-k.driftDir;k.cutTime=k.dtap=k.twice=k.easy=k.kick=0;k.cutPart=clamp(k.slip*k.driftDir/T.cutShallow,T.cutLeast,1);
      k.bleed+=T.cutLoss*Math.max(clamp((k.slip*k.driftDir-T.cutThin)/(T.cutDeep-T.cutThin)),k.driftTime<T.cutSoon?.7:0);k.events.push('cut');}
    // 커팅하려다 드리프트 키가 조금 먼저 눌린 것일 수 있어, 잠깐 기다린 뒤에 더블 드리프트로 받는다.
    else if(k.twice>0&&(k.twice-=dt)<=0){k.twice=0;if(along){
      // 톡 건 드리프트를 반대 방향키로 세우던 중에 다시 누른 것은 더블이 아니라 숏풀이다. 차가 다 서기를 기다리지 않는다.
      if(!k.cut&&k.brief&&k.back>.04&&k.driftTime<T.shortFullLate){k.rate=T.shortFullRate;k.follow=0;k.after=false;beginDrift(k,k.driftDir,T.kickTime);k.events.push('drift');}
      else if(k.drags&&!k.cut){k.kick=T.kickTime*T.dragKick;k.held=0;k.events.push('double');}
      else{k.kick=T.kickTime*T.easyKick;k.easy=T.easyTime;k.cut=false;k.events.push('double');}}}
  }
  // 커팅한 반대 방향키와 드리프트 키를 떼지 않고 계속 누르고 있으면 그쪽 드리프트로 이어 간다. 순간 부스터를 쓰면 곧게 나가려는 것이다.
  if(k.carry){
    if(!input.drift||input.steer*k.carryDir<=.3||k.mini>0||reeling||input.brake)k.carry=0;
    else if((k.carry+=dt)>T.carryHold&&!k.drifting){if(ahead>T.driftMinSpeed)flipOver(k,k.carryDir,T.carryKick,T.flipCutLoss);k.carry=0;}
  }
  // ---- 힘 ----
  // 차에는 관성이 있다. 엔진은 코가 향한 쪽으로 밀고, 타이어는 옆으로 미끄러지는 것을 막고, 저항은 가던 방향의 반대로 당긴다.
  const big=k.boost>0||k.start>0,small=k.mini>0,gas=input.gas&&!input.brake,on=big||small||gas;
  const hold=k.drifting&&input.drift&&!k.locked,dir=k.driftDir,lean=k.steer*dir,free=k.drifting&&!hold,easy=k.drifting&&k.easy>0&&lean>-.1,lift=k.slip*dir;
  // 버튼을 뗀 뒤: 기준 각도를 넘었으면 끌기, 넘을 기세면 잠깐 기다리고, 아니면 바퀴가 길을 다시 움켜쥐며 곧 끝난다.
  if(!free||k.cut)k.drag=k.dragMore=k.ease=0;
  else if(k.drag){k.drag+=dt;if(lean>.3)k.dragMore=Math.min(T.dragMore,k.dragMore+dt);if(k.drag>T.dragRest*clamp((k.driftPeak-T.dragAngle)/T.dragSpan)+k.dragMore)k.ease+=dt*T.letGo/T.dragFade;}
  else if(lean<=-.1||k.v<T.dragSpeed||k.ease>=T.letGo||k.held<T.dragHold&&!k.drags)k.ease+=dt;
  else if(lift>T.dragAngle){k.drag=dt;k.ease=0;k.drags++;k.events.push('drag');}
  else if(lift+k.swing*T.dragReach<T.dragAngle)k.ease+=dt;
  const tow=k.drag>0&&lean>-.1,surge=free&&k.boost>0&&!k.cut&&lean>-.1,letGo=free&&!k.cut?clamp(k.ease/T.letGo):0;
  const calm=hold&&!k.cut?clamp((k.held-T.holdIn)/T.holdOver)*T.holdEase:0,held=(a,b)=>a+(b-a)*calm;
  let top=big?T.boostSpeed:small?k.over?T.linkSpeed:T.miniSpeed:T.topSpeed,push=k.boost>0?T.boostAccel:big?T.startAccel:small?T.miniAccel*(k.over?T.linkPush:1):T.accel;
  const thin=big&&free&&Math.abs(k.slip)<T.thinMax;k.glide=thin?k.glide+dt:0;if(thin)top*=T.dragBoost+T.glideBoost*clamp(k.glide/T.glideTime);else if(surge&&k.drag)top*=T.dragTop;
  if(k.offroad)top*=big?.82:.55;
  const back=k.v<0,way0=k.way;let vx=Math.sin(k.way)*k.v,vz=Math.cos(k.way)*k.v;const sf=Math.sin(k.a),cf=Math.cos(k.a),s=Math.abs(k.v);
  if(on&&!back||on&&gas){
    // 저항은 속도의 제곱에 비례해 최고 속도에서 엔진과 비긴다. 최고 속도를 넘으면(부스터 뒤, 풀밭) 더 세게 당긴다.
    const pull=push*(surge?T.dragPush:free&&!k.cut?T.escape:held(1,T.escape)),drag=s>top?pull+(s-top)*(k.offroad?2.6:T.coast):pull*(s/top)**2,q=s>.01?drag/s:0;
    vx+=(sf*pull-vx*q)*dt;vz+=(cf*pull-vz*q)*dt;
  }
  if(input.brake){
    if(!back&&s>.6){const q=Math.min(s,(k.drifting?T.slideBrake:T.brake)*dt)/s;vx-=vx*q;vz-=vz*q;}
    else if(s<11||!back){vx-=sf*12*dt;vz-=cf*12*dt;}
  }else if(!on&&s>0){const q=Math.min(s,7*dt)/s;vx-=vx*q;vz-=vz*q;}
  // 타이어: 드리프트 중에는 옆으로 버티는 힘이 크게 줄어 관성으로 미끄러진다.
  let fwd=vx*sf+vz*cf,side=vx*cf-vz*sf;const D=Math.max(k.drifting?T.slideLow:6,Math.hypot(fwd,side)),before=Math.hypot(fwd,side);
  // 드리프트가 끝나거나 벽에 부딪힌 뒤에는 타이어가 잠깐에 걸쳐 다시 길을 움켜쥔다.
  k.grip=k.drifting?letGo:Math.min(1,k.grip+dt/(k.daze>0?T.dazeGrip:T.catchTime));
  const slide=(k.cut?T.gripCut:hold?held(T.gripHold,T.gripFree):T.gripFree)*(easy?T.easyGrip:1),tire=T.tire*(slide+(1-slide)*k.grip);
  side*=Math.exp(-tire/D*dt);
  // 옆 미끄럼이 사라지며 잃는 속도의 일부는 앞으로 가는 힘으로 돌려받는다.
  const after=Math.hypot(fwd,side),keep=after>1?1+(before-after)*(easy?T.easyKeep:surge?T.dragKeep:T.keepDrift+(T.keepGrip-T.keepDrift)*k.grip)/after:1;fwd*=keep;side*=keep;
  vx=sf*fwd+cf*side;vz=cf*fwd-sf*side;
  if(k.bleed>0){const n=Math.hypot(vx,vz),q=Math.min(k.bleed,T.bleedRate*dt);k.bleed-=q;if(n>1){vx-=vx/n*q;vz-=vz/n*q;}}// 깎이는 속도는 한 번에 빠지지 않고 스르르 빠진다
  const now=Math.hypot(vx,vz),rear=!k.drifting&&(back||now<3)&&fwd<0;
  k.v=rear?-now:now;if(now>.05)k.way=Math.atan2(rear?-vx:vx,rear?-vz:vz);else k.way=k.a;
  // ---- 차체 회전 ----
  // 드리프트 중에는 회전에도 관성이 있어, 한 번 돌기 시작하면 키를 놓아도 바로 멈추지 않는다.
  if(k.drifting){
    k.driftTime+=dt;k.loose=along||hold?0:k.loose+dt;k.off=hold?0:k.off+dt;if(hold)k.held+=dt;if(k.cut)k.cutTime+=dt;
    let r=k.spin*dir,angle=wrap(k.a-k.way)*dir;
    if(lean<-.3&&!k.cut)k.back+=dt;
    // 커팅은 키를 톡 치든 꾹 누르든 똑같이, 차 코를 가던 방향에 맞춰 세운다.
    const over=k.cut&&lean<-.3&&(k.swift?against&&k.cutTime>T.swiftOver*k.cutPart:hold&&k.cutTime>T.cutPass*k.cutPart),upright=k.cut&&!over&&!along;
    if(upright){const p=clamp(k.cutTime/(k.swift?T.swiftRamp:T.cutRamp))**2;r+=clamp(-angle*T.cutSpring**2*p-2*T.cutDamp*T.cutSpring*Math.sqrt(p)*r,-T.cutHard,T.cutHard)*dt;}
    if(k.kick>0){
      // 차가 반대로 돌고 있을 때 건 드리프트는 먼저 그 회전을 이겨 낸 다음 힘을 받는다.
      if(r<0){k.kick-=dt*.3;r+=T.kickBack*dt;}
      else{k.kick-=dt;r+=T.kick*dt;}
    }
    if(!upright){
      const turn=over&&k.swift?T.swiftPush*lean:lean<0?(hold?T.spinFlip:T.spinBack)*lean:(angle<0&&!k.cut?T.spinFlip:hold?held(T.spinHold,T.spinIn):tow?T.dragTurn:T.spinIn)*lean;// 차체가 아직 반대로 기울어 있으면 역방향처럼 힘 있게 넘긴다
      // 끌기: 회전이 0으로 잦아드는 대신, 차가 길을 도는 빠르기를 따라가 기울기가 이어진다.
      const along2=(tow||surge)&&angle>0?clamp(wrap(k.way-way0)*dir/dt,0,2)*T.dragFollow*(1-letGo):0;
      r+=(turn-(r-along2)*(hold?held(T.dampHold,T.dampFree):tow?T.dragDamp:T.dampFree))*dt;
      // 버튼을 뗐으면 드리프트 회전이 평소 회전으로 돌아온다
      if(letGo&&lean>-.1)r+=(lean*(T.turnSlow+(T.turnFast-T.turnSlow)*clamp(now/T.topSpeed))-r)*(1-Math.exp(-T.spinGrip*letGo*dt));
      // 너무 깊으면 버텨 준다. 드리프트 키를 계속 누르면 조금 더 깊이 들어간다.
      const deep=angle-(easy?T.easyDeep:hold?held(T.deepHold,T.deepFree):tow?T.dragDeep:T.deepFree);if(deep>0)r-=(deep*T.deepPush+Math.max(0,r)*4)*dt;
    }
    if(Math.abs(r)>T.spinMax)r-=(r-Math.sign(r)*T.spinMax)*Math.min(1,14*dt);
    k.spin=r*dir;
  }else{
    const rate=(T.turnSlow+(T.turnFast-T.turnSlow)*clamp(now/T.topSpeed))*clamp(now/7);
    k.stuck=now<14&&(k.stuck>0||k.hit>0)?k.stuck+dt:Math.max(0,k.stuck-dt*2);// 벽에 박혀 거의 멈춘 시간
    const settle=k.steer*k.driftDir<0?1-(1-T.settleLow)*clamp(k.settle/T.settle):1;
    k.spin+=(k.steer*rate*settle*(.25+.75*k.grip)*(k.v<0?-1:1)-k.spin)*(1-Math.exp(-(T.dampLoose+(T.spinGrip-T.dampLoose)*k.grip)*dt));
    // 벽에 박혀 멈췄으면 제자리에서도 핸들이 먹고, 가만히 있으면 코가 천천히 길 쪽으로 나온다.
    if(k.stuck>.15&&!input.brake){const off=wrap(k.trackA-k.a),want=Math.abs(k.steer)>.2?k.steer*T.stuckTurn:Math.abs(off)>.3&&k.stuck>.4?Math.sign(off)*T.stuckTurn*.7:0;if(want)k.spin+=(want-k.spin)*(1-Math.exp(-7*dt));}
  }
  k.a+=k.spin*dt;{const was=k.slip;k.slip=wrap(k.a-k.way);k.swing=k.drifting?wrap(k.slip-was)*k.driftDir/dt:0;}
  // ---- 드리프트가 이어지는지, 끝나는지 ----
  if(k.drifting){
    const angle=k.slip*dir;k.driftPeak=Math.max(k.driftPeak,angle);
    // 게이지는 처음부터 끝까지 일정하게 차고, 빠를수록 많이 찬다. 조금만 기울어도 다 차서, 깊게 꺾으면 속도만 잃는다.
    // 다 차면 거기서 멈춘다. 부스터는 드리프트가 끊길 때 생긴다.
    fill(k,Math.min(1,Math.sin(Math.min(Math.PI/2,Math.abs(angle)))/T.gaugeFull)**2*(k.v/43)**T.gaugeSpeed*T.gauge*k.rate*dt);
    // 드리프트가 채 걸리기 전에 반대쪽으로 꺾었으면 그 드리프트는 없던 일로 하고, 새로 누르는 쪽을 받는다.
    if(k.v<9||k.driftPeak<T.catchAngle&&angle<-.03&&lean<-.3&&k.driftTime>.12&&!k.flip)endDrift(k,0);
    else if((hold||k.swift&&k.cut&&against)&&lean<-.3){
      // 반대쪽 두 키를 계속 누르고 있으면 멈추지 않고 그대로 반대쪽 드리프트로 넘어간다.
      // 방금 건 드리프트에서는 핸들이 아직 반대쪽에 남아 있을 수 있어, 실제로 반대 키를 누르고 있을 때만 넘긴다.
      if(against&&angle<-(k.cut&&k.swift?T.swiftAngle:T.flipAngle)&&(k.cut?k.cutTime>(k.swift?T.swiftOver:T.flipHold)*k.cutPart:k.driftTime>.1))flipOver(k,-dir,k.cut&&k.swift?T.flipKick:0,k.cut?T.flipCutLoss:T.flipLoss);
    }else if(k.driftTime>.2&&k.kick<=0&&angle<(k.cut?T.cutAngle:T.catchAngle+letGo*T.letTurn*Math.max(0,lean))&&(!k.cut||!k.swift||angle>-T.cutBack&&Math.abs(k.spin)<T.cutCalm)&&(k.driftPeak>T.catchAngle||k.driftTime>.5)){
      // 차 코와 가는 방향이 다시 맞으면 타이어가 길을 움켜쥐며 드리프트가 끝난다. 드리프트 키를 누른 채여도 방향키를 놓았고 차가 똑바로 서 있으면 끝난다.
      k.still=hold?lean<.3?k.still+dt:0:1;if(k.still>.1)endDrift(k,k.cut?2:1);
    }else k.still=0;
    // 커팅하다가 키를 떼지 않고 다시 원래 쪽으로 꺾은 경우: 차가 이미 섰으면 커팅은 끝난 것이고(이어서 새 드리프트), 아직이면 하던 드리프트로 돌아간다.
    if(k.drifting&&k.cut&&hold&&along&&lean>.3){if(angle<T.cutAngle)endDrift(k,2);else k.cut=false;}
  }
  // 자동 게이지: 드리프트도 부스터도 쓰지 않고 달리는 동안 조금씩 찬다
  k.idle=!k.drifting&&k.boost<=0&&k.start<=0&&k.mini<=0&&!k.offroad&&k.v>T.autoSpeed;
  if(k.idle)k.gauge=Math.min(100,k.gauge+T.autoGauge*dt);if(!k.drifting)bank(k);
  k.x+=Math.sin(k.way)*k.v*dt;k.z+=Math.cos(k.way)*k.v*dt;
  // 길에서의 위치와 울타리
  let at=locate(track,k.x,k.z,k.node);
  // 차체 네 귀퉁이 중 먼저 닿는 곳에 힘을 받는다. 코부터 닿으면 코가, 꽁무니부터 닿으면 꽁무니가 튕겨 나온다.
  {
    const out=Math.sign(at.side)||1,nx=Math.cos(at.a)*out,nz=-Math.sin(at.a)*out,sn=Math.sin(k.a),cn=Math.cos(k.a),f=sn*nx+cn*nz,l=cn*nx-sn*nz;
    const over=Math.abs(at.side)+Math.abs(f)*T.long+Math.abs(l)*T.wide-(T.half+T.verge-.12);
    if(over>0){
      k.x-=nx*over;k.z-=nz*over;
      const lever=T.round*f*l;// 앞뒤가 둥글어서, 비스듬히 닿으면 늘 벽을 따라 도는 쪽으로 밀린다
        let wx=Math.sin(k.way)*k.v,wz=Math.cos(k.way)*k.v;
      const into=wx*nx+wz*nz+k.spin*lever*.5;
      if(into>0){
        const hard=into>T.wallHard,j=(1+(hard?T.bounce:.1))*into/(1+lever*lever/T.heft);
        wx-=nx*j;wz-=nz*j;const out2=wx*nx+wz*nz,tx=wx-nx*out2,tz=wz-nz*out2,slip=Math.hypot(tx,tz),rub=slip>.1?Math.min(T.rub*j,.4*slip)/slip:0;wx-=tx*rub;wz-=tz*rub;
        k.spin+=clamp(-j*lever/T.heft*(hard?T.wallSpin:T.wallPush),-T.wallTurn,T.wallTurn);
        const n=Math.hypot(wx,wz),rear=k.v<0;k.v=rear?-n:n;if(n>.05)k.way=Math.atan2(rear?-wx:wx,rear?-wz:wz);
        if(hard){
          // 드리프트 중에 비스듬히 스친 정도면 속도만 잃고 이어진다. 세게 부딪히면 드리프트가 풀리고, 모은 게이지와 순간 부스터를 잃는다.
          const graze=k.drifting&&into<T.wallBreak;
          if(k.hit<.12)k.events.push(!graze&&(k.charge>12||k.minis)?'lose':'hit');k.hit=.3;k.jolt=clamp(into/28);k.joltSide=out*Math.sign(l||1);
          if(!graze){k.gauge=Math.max(0,k.gauge-k.charge);k.drifting=k.cut=k.flip=false;k.kick=k.easy=k.charge=k.window=k.minis=k.mini=k.links=k.link=0;k.grip=0;k.daze=T.daze*(.5+k.jolt);}
        }
      }
      k.slip=wrap(k.a-k.way);
    }
    at=locate(track,k.x,k.z,k.node);
  }
  let moved=at.along-((k.prog%track.length)+track.length)%track.length;
  if(moved>track.length/2)moved-=track.length;if(moved<-track.length/2)moved+=track.length;
  k.prog+=moved;k.node=at.node;k.side=at.side;k.trackA=at.a;k.offroad=Math.abs(at.side)>T.half;
  // 되돌아가라는 표시: 앞으로 몰면서 .3초 넘게 거꾸로 가면 켠다. 벽에 닿거나 미끄러져도 그대로 두고, 코가 길 쪽을 보거나 다시 앞으로 가야 끈다.
  const nose=Math.abs(wrap(k.a-at.a)),run=k.v*Math.cos(k.way-at.a);
  k.astray=(k.wrongWay?nose<1.1||run>3:k.v>0&&run<-6&&nose>1.4)?k.astray+dt:0;
  if(k.astray>(k.wrongWay?.15:.3)){k.wrongWay=!k.wrongWay;k.astray=0;}
}
function resetKart(track,k){
  const p=pointAt(track,k.prog);
  Object.assign(k,{x:p.x,z:p.z,a:p.a,way:p.a,v:0,slip:0,side:0,drifting:false,cut:false,flip:false,spin:0,kick:0,grip:1,bleed:0,easy:0,drag:0,drags:0,dragMore:0,ease:0,swing:0,daze:0,early:0,charge:0,boost:0,mini:0,minis:0,start:0,window:0,tap:0,link:0,links:0,dtap:0,settle:0,ended:0,hit:0,steer:0,
    stuck:0,jolt:0,locked:false,wait:0,push:0,anti:0,back:0,still:0,earned:false,held:0,driftTime:0,driftPeak:0,twice:0,follow:0,glide:0,wrongWay:false,astray:0});
}

// ---- 한 판 ----
// 시계는 출발 신호가 0초다. 그 전에는 음수.
function newRace(track,laps=2,auto=false){return {track,laps,time:-4.2,kart:Object.assign(newKart(track),{auto}),lapTimes:[],done:false,total:0,early:false,trail:[],nextTrail:0};}
function stepRace(race,input,dt){
  const {kart:k,track}=race,before=k.prog,was=race.time;race.time+=dt;
  // 출발 부스터: 신호 직전·직후에 가속을 '막' 눌러야 한다. 버튼이 켜진 뒤 너무 일찍 누르면 그 판에는 안 나온다.
  if(input.gasTap&&race.time>=-TUNE.startCue&&race.time<-TUNE.startWindow)race.early=true;
  if(input.gasTap&&Math.abs(race.time)<=TUNE.startWindow&&!race.early)race.jump=true;
  if(race.time<0)return;
  if(was<0)k.events.push('go');
  if(race.jump){race.jump=false;k.start=TUNE.startTime;k.events.push('start');}
  if(race.time>=race.nextTrail&&!race.done){race.trail.push(+k.x.toFixed(2),+k.z.toFixed(2),+wrap(k.a).toFixed(2));race.nextTrail+=.1;}
  stepKart(track,k,input,dt);
  if(race.done)return;
  const goal=(race.lapTimes.length+1)*track.length;
  if(k.prog>=goal){
    const t=was+dt*clamp((goal-before)/Math.max(1e-6,k.prog-before));
    race.lapTimes.push(t-race.lapTimes.reduce((a,b)=>a+b,0));
    if(race.lapTimes.length===race.laps){race.done=true;race.total=Math.round(t*100);k.events.push('finish');}
    else k.events.push('lap');
  }
}

// ---- 자동 주행(첫 화면 배경과 시험용) ----
// skill 0은 드리프트 없이, 1은 드리프트와 부스터, 2는 커팅까지 쓴다.
function newPilot(skill=1){return {skill,drift:false};}
function pilot(track,k,p){
  // 조금 앞의 길을 보고, 달릴 때는 가는 방향을, 드리프트 중에는 차 코가 향할 곳을 맞춘다.
  const v=Math.max(0,k.v),aim=pointAt(track,k.prog+11.3+v*.79),to=Math.atan2(aim.x-k.x,aim.z-k.z),off=wrap(to-k.way),was=p.drift;
  const bend=wrap(pointAt(track,k.prog+16+v*.85).a-k.way);let steer,brake=false,cut=false;
  if(k.drifting&&!k.cut){
    // 가는 방향이 길에 맞을 때까지 버튼을 누르고 있고, 깊이는 방향키로 맞춘다
    const d=k.driftDir,need=wrap(to-k.a)*d-k.spin*d*.14+.3;
    p.drift=off*d>(was?.1:.35)&&Math.abs(k.slip)<1;steer=need>.06?d:need<0?-d:0;
    if(p.skill>1&&need<-.12&&k.driftTime>.3){cut=p.drift=true;steer=-d;}
  }else if(k.cut){p.drift=false;steer=0;}
  else{
    steer=clamp(off*5,-1,1);p.drift=!!p.skill&&Math.abs(bend)>.53&&Math.abs(off)>.18&&k.v>24&&bend*off>0;
    if(!p.skill)brake=k.v>30&&Math.abs(wrap(pointAt(track,k.prog+26).a-k.way))>.75;
  }
  const straight=Math.abs(bend)<.35&&!k.drifting;
  return {steer,gas:!brake,brake,drift:p.drift,driftTap:cut||p.drift&&!was,gasTap:p.skill>0&&k.minis>0&&k.boost<=0&&k.start<=0&&!k.drifting&&k.mini<=TUNE.miniTime-.15,boostTap:p.skill>0&&straight&&k.slots>0&&k.boost<=0};
}
// 고를 수 있는 조작감. 적지 않은 값은 기본(mid)과 같다.
const STYLES={
  soft:{gripHold:.3,gripFree:.5,keepDrift:.82,kick:10,spinHold:6,spinIn:3.8,spinBack:8,dampFree:3,deepHold:1.05,deepFree:.9},   // 덜 밀리고 빨리 선다
  mid:{},
  deep:{gripHold:.17,gripFree:.33,keepDrift:.8,kick:12.5,spinHold:7.4,spinIn:3.2,spinBack:6.4,dampFree:2.4,deepHold:1.18,deepFree:1}, // 관성이 커서 더 깊게, 더 오래 밀린다
};
const api={TUNE,STYLES,DEFAULTS:{...TUNE},POINTS,buildTrack,locate,pointAt,newKart,stepKart,resetKart,newRace,stepRace,newPilot,pilot,wrap,clamp};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Race=api;
})(typeof window==='undefined'?globalThis:window);
