// 화면 그리기. 규칙은 race-logic.js, 모형은 model-kart.js, 풍경은 model-world.js가 맡고 여기서는 받은 상태를 그린다.
// 만드는 데 몇 초가 걸려서 조금씩 만든다. race-play.js가 이어 부르며 그 사이에 화면과 버튼이 움직인다.
window.createRaceView=function*(canvas,track,calm){
'use strict';
const K=window.KartShapes,{T,TAU,mix,clamp,paint}=K,{TUNE,wrap}=window.Race;
const gl=canvas.getContext('webgl2',{antialias:true,alpha:false,powerPreference:'high-performance'});
if(!gl)throw Error('webgl2');
const renderer=new T.WebGLRenderer({canvas,context:gl,antialias:true});
renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=1.02;renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
const scene=new T.Scene(),cam=new T.PerspectiveCamera(62,1,.3,1500);
scene.fog=new T.Fog('#c4e9f5',150,560);
const air=new T.HemisphereLight('#e2f3ff','#a9b46a',1.75);scene.add(air);
const sun=new T.DirectionalLight('#fff0cc',2.9),SUN=new T.Vector3(-60,72,-40).normalize(),BOX=34;sun.castShadow=true;
Object.assign(sun.shadow.camera,{left:-BOX,right:BOX,top:BOX,bottom:-BOX,near:10,far:190});sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0006;sun.shadow.normalBias=.06;scene.add(sun,sun.target);
yield;
const env=window.kartEnv(renderer);
yield .02;

function hills(x,z){
  const far=Math.max(0,Math.hypot(x+6,z-108)-215);
  return 3.4*Math.sin(x*.021+1)*Math.cos(z*.019)+1.9*Math.sin((x+z)*.029)+Math.min(34,far*far*.004);
}
// 길은 좌우로 평평하다. 길 가운데 높이를 앞뒤로 고르게 편 뒤, 길 밖 22m에 걸쳐 언덕과 잇는다.
const FLAT=TUNE.half+TUNE.verge+1.5,road=(()=>{
  const N=track.nodes,n=N.length;let a=N.map(p=>hills(p.x,p.z));
  for(let round=0;round<2;round++)a=a.map((_,i)=>{let s=0;for(let j=-14;j<15;j++)s+=a[(i+j+n)%n];return s/29;});
  const mid=a.reduce((x,y)=>x+y,0)/n;return a.map(v=>mid+(v-mid)*.6);
})();
track.nodes.forEach((p,i)=>p.y=road[i]);
// 땅 높이. 길도 카트도 이 높이를 따른다.
function H(x,z,sink=0){
  const N=track.nodes,n=N.length;let b=0,best=1e9;
  for(let i=0;i<n;i++){const p=N[i],d=(p.x-x)*(p.x-x)+(p.z-z)*(p.z-z);if(d<best){best=d;b=i;}}
  if(best>(FLAT+24)*(FLAT+24))return hills(x,z);
  const p=N[b],f=((x-p.x)*Math.sin(p.a)+(z-p.z)*Math.cos(p.a))/track.step,i=f<0?(b+n-1)%n:b,t=clamp(f<0?1+f:f),y=mix(road[i],road[(i+1)%n],t);
  let q=clamp((Math.sqrt(best)-FLAT)/22);q=q*q*(3-2*q);return mix(y-sink,hills(x,z),q);
}
const crowd=window.createGuests(env),world=yield* K.share(.02,.88,window.createWorld(scene,track,crowd,env,H,n=>n.y,calm,air));
yield .88;
const post=window.Race.pointAt(track,-1.1),signal=window.createSignal(scene,env,crowd,{x:post.x,y:H(post.x,post.z)+3.4,z:post.z,a:post.a,size:.54},calm);
yield;
const make=window.createKartModel(env);yield;
const kart=make(false);yield;
const ghost=make(true);yield .92;
scene.add(kart.root,ghost.root);ghost.show(false);
// 달릴 때 보이는 카트와 주인의 크기. 모형만 줄이며 닿는 폭과 카메라는 그대로다. 결과 무대는 손님과 키를 맞춘 자리라 줄이지 않는다.
const SIZE=.86,BACK=9,UP=4,AIM=.8;let fit=SIZE;const resizeKart=n=>{fit=n;kart.root.scale.setScalar(n);ghost.root.scale.setScalar(n);};resizeKart(SIZE);
// 그림자를 끈 느린 기기에서 카트 밑에 까는 동그란 그림자
const soft=paint(128,128,(g)=>{const s=g.createRadialGradient(64,64,8,64,64,62);s.addColorStop(0,'rgba(40,20,20,.75)');s.addColorStop(1,'rgba(40,20,20,0)');g.fillStyle=s;g.fillRect(0,0,128,128);});
const drop=new T.Mesh(new T.PlaneGeometry(3.6,5),new T.MeshBasicMaterial({map:soft,transparent:true,depthWrite:false,opacity:.5}));scene.add(drop);
const pitchAt=k=>{const e=1.1,x=Math.sin(k.a)*e,z=Math.cos(k.a)*e;return -Math.atan2(H(k.x+x,k.z+z)-H(k.x-x,k.z-z),2*e);};

// ---- 바퀴 자국 ----
const SKIDS=420,skid=new T.BufferGeometry(),skidPos=new Float32Array(SKIDS*18),skidUv=new Float32Array(SKIDS*12),skidInk=new Float32Array(SKIDS*24).fill(1);
skid.setAttribute('position',new T.BufferAttribute(skidPos,3));skid.setAttribute('uv',new T.BufferAttribute(skidUv,2));skid.setAttribute('color',new T.BufferAttribute(skidInk,4));
const brush=paint(64,256,(g)=>{const d=g.createImageData(64,256),dry=Array.from({length:64},(_,x)=>Math.sin(x*12.9898)*43758.5453%1);
  for(let y=0;y<256;y++)for(let x=0;x<64;x++){const t=y/256*TAU,side=Math.min(x,63-x)-2.5-1.6*Math.sin(t*3+(x<32?0:2))-Math.sin(t*7+(x<32?1:4)),tread=Math.abs(x-31.5)<2.5?.35:1,gap=Math.sin(t*(2+Math.abs(dry[x]*5|0))+dry[x]*9)>.55+.4*Math.abs(dry[(x+9)%64])?.45:1;
    d.data.set([44,32,38,255*clamp(side/2.5)*tread*gap*.72],(y*64+x)*4);}g.putImageData(d,0,0);},{repeat:true});
const skidMesh=new T.Mesh(skid,new T.MeshBasicMaterial({map:brush,vertexColors:true,transparent:true,side:T.DoubleSide,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2}));skidMesh.frustumCulled=false;scene.add(skidMesh);
yield;
let skidAt=0,tracks=null,laid=0,ink=0,long=0;
function rear(k,s){const d=.98*fit,x=k.x-Math.sin(k.a)*d+Math.cos(k.a)*s*d,z=k.z-Math.cos(k.a)*d-Math.sin(k.a)*s*d;return [x,H(x,z)+.13,z];}
function mark(k){
  if(!k.drifting){ // 뗀 자리는 붓을 든 것처럼 흐려진다
    if(tracks&&laid>2){for(let b=1;b<5;b++){const at=(skidAt-b+SKIDS)%SKIDS,old=b<3;for(const j of old?[0,1,2,3,4,5]:[2,3,5])skidInk[(at*6+j)*4+3]*=old&&[2,3,5].includes(j)?0:.5;}skid.attributes.color.needsUpdate=true;}
    tracks=null;laid=0;return;}
  const now=[-1,1].map(s=>rear(k,s)),far=tracks?Math.hypot(now[0][0]-tracks[0][0],now[0][2]-tracks[0][2]):0;
  if(tracks&&far<.7)return;
  if(tracks){const next=Math.min(1,(laid+1)/4)*(.6+.4*Math.min(1,Math.abs(k.slip)/.5)),from=long/3.2,to=(long+far)/3.2;now.forEach((b,i)=>{
    const a=tracks[i],l=Math.hypot(b[0]-a[0],b[2]-a[2])||1,u=(b[2]-a[2])/l*.24*fit,w=-(b[0]-a[0])/l*.24*fit;
    const q=[[a[0]+u,a[1],a[2]+w],[a[0]-u,a[1],a[2]-w],[b[0]+u,b[1],b[2]+w],[b[0]-u,b[1],b[2]-w]];
    skidPos.set([0,1,2,2,1,3].flatMap(j=>q[j]),skidAt*18);skidUv.set([0,from,1,from,0,to,0,to,1,from,1,to],skidAt*12);[ink,ink,next,next,ink,next].forEach((v,j)=>skidInk[(skidAt*6+j)*4+3]=v);skidAt=(skidAt+1)%SKIDS;
  });ink=next;long=(long+far)%320;laid++;}else ink=0;
  for(const n of ['position','uv','color'])skid.attributes[n].needsUpdate=true;tracks=now;
}
// ---- 연기, 불똥, 잎 ----
const PUFFS=260,puffs=Array.from({length:PUFFS},()=>({life:0})),pGeo=new T.BufferGeometry(),pPos=new Float32Array(PUFFS*3),pCol=new Float32Array(PUFFS*4),pSize=new Float32Array(PUFFS),pKind=new Float32Array(PUFFS),pSpin=new Float32Array(PUFFS),pGo=new Float32Array(PUFFS*3);
for(const [n,a,c] of [['position',pPos,3],['tint',pCol,4],['size',pSize,1],['kind',pKind,1],['spin',pSpin,1],['go',pGo,3]])pGeo.setAttribute(n,new T.BufferAttribute(a,c));
// 한 장에 넷: 뭉게 연기 둘, 길쭉한 불똥, 동그란 조각
const CLOUD=[[[64,70,30],[38,76,20],[90,77,21],[50,50,20],[79,48,22],[65,90,19]],[[60,66,32],[92,70,18],[34,64,17],[74,44,19],[48,87,18],[80,88,17]]];
const puffTex=paint(512,128,(g)=>{g.clearRect(0,0,512,128);
  CLOUD.forEach((balls,i)=>{const fill=(dx,dy,cut,c)=>{g.fillStyle=c;for(const [x,y,r] of balls){g.beginPath();g.arc(i*128+x+dx,y+dy,Math.max(1,r-cut),0,TAU);g.fill();}};g.save();g.shadowColor='#ffffff';g.shadowBlur=5;fill(0,0,1,'#d9d2df');g.restore();fill(-2.5,-4,4,'#f4f0f6');fill(-5,-8,9,'#ffffff');});
  g.save();g.translate(320,64);const s=g.createLinearGradient(-56,0,56,0);s.addColorStop(0,'#ffffff00');s.addColorStop(.6,'#ffffffdd');s.addColorStop(1,'#ffffff');g.fillStyle=s;g.beginPath();g.moveTo(-56,0);g.quadraticCurveTo(20,-13,50,-9);g.arc(50,0,9,-Math.PI/2,Math.PI/2);g.quadraticCurveTo(20,13,-56,0);g.fill();g.restore();
  g.fillStyle='#fff';g.shadowColor='#fff';g.shadowBlur=4;g.beginPath();g.arc(448,64,34,0,TAU);g.fill();});
yield;
const pMat=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{zoom:{value:600},map:{value:puffTex}},
  // 불똥은 날아가는 쪽으로 눕고, 카메라에 닿을 만큼 가까운 연기는 스러져 앞을 가리지 않는다
  vertexShader:'attribute vec4 tint;attribute float size,kind,spin;attribute vec3 go;uniform float zoom;varying vec4 c;varying float k;varying vec2 r;void main(){c=tint;k=kind;vec4 p=modelViewMatrix*vec4(position,1.);c.a*=smoothstep(1.6,4.2,-p.z);float shape07=mod(kind,4.);float round=shape07<1.5?1.:0.;gl_Position=projectionMatrix*vec4(p.xyz*(1.-min(.8,size*mix(.5,1.,round)/max(.5,-p.z))),1.);gl_PointSize=size*zoom/max(.5,-p.z);float a=spin;if(shape07>1.5&&shape07<2.5){vec3 v=mat3(modelViewMatrix)*go;vec2 d=v.xy*-p.z+p.xy*v.z;a=atan(d.y,d.x);}r=vec2(cos(a),sin(a));}',
  fragmentShader:'uniform sampler2D innStreak;uniform sampler2D innMist;uniform sampler2D innSpark;uniform sampler2D map;varying vec4 c;varying float k;varying vec2 r;void main(){vec2 q=vec2(gl_PointCoord.x-.5,.5-gl_PointCoord.y);if(dot(q,q)>.25)discard;q=vec2(q.x*r.x+q.y*r.y,q.y*r.x-q.x*r.y);if(k>8.){vec4 a=texture2D(innStreak,q+.5);gl_FragColor=vec4(mix(c.rgb,vec3(1.),.43*a.a),a.a*c.a);return;}if(k>3.5){vec4 a;if(k>5.5){a=texture2D(innSpark,q+.5);}else{a=texture2D(innMist,vec2((q.x+.5+floor(k-3.5))*.5,q.y+.5));}gl_FragColor=vec4(a.rgb,c.a*a.a);return;}vec4 t=texture2D(map,vec2((q.x+.5+floor(k+.5))*.25,q.y+.5));gl_FragColor=vec4(c.rgb*t.rgb,c.a*t.a);if(gl_FragColor.a<.01)discard;}'});
const pMesh=new T.Points(pGeo,pMat);pMesh.frustumCulled=false;pMesh.renderOrder=4;scene.add(pMesh);
let puffAt=0,owed=0,bumped=0;const kartGo=[0,0,0];
function puff(at,vel,color,size,life,grow,kind=0,ink07=0){Object.assign(puffs[puffAt],{p:[...at],v:vel,c:color,size,life,ink07,full:life,grow,kind:kind||(Math.random()<.5?0:1),spin:(Math.random()-.5)*1.1});puffAt=(puffAt+1)%PUFFS;}
const SMOKE=[1,1,1],SPARK=[1,.74,.16],BLUE=[.5,.82,1],LINE=2,DOT=3,r=()=>Math.random()-.5;
// 카트를 얼마나 따라가는지(keep)와 거기서 옆, 위, 뒤로 튀는 빠르기
function toss(k,keep,side,up,back=0){const c=Math.cos(k.way),n=Math.sin(k.way),f=k.v*keep-back;return [n*f+c*side,up,c*f-n*side];}
function emit(k,dt){
  const big=k.boost>0||k.start>0,fast=big||k.mini>0,{grit}=world.zoneAt(k.x,k.z),deep=Math.min(1,Math.abs(k.slip)/.5); // 길 밖에서 튀는 조각만 구간 색
  kartGo[0]=Math.sin(k.way)*k.v;kartGo[2]=Math.cos(k.way)*k.v;
  owed+=dt*(k.drifting?34+deep*56:fast?38:k.offroad&&k.v>8?36:Math.abs(k.v)<4?6:0);
  while(owed>1){owed--;const s=Math.random()<.5?-1:1,at=rear(k,s);
    if(k.drifting&&Math.random()<.36){at[1]+=.06;puff(at,toss(k,.72,s*(1+Math.random()*4)+r()*3,2.2+Math.random()*4,Math.random()*4),SPARK,.91,.3,0,LINE,4);}
    else if(k.drifting){at[1]+=.12;puff(at,toss(k,.62,s*(1.2+Math.random()*1.6)+r()*1.4,.7+Math.random()*1.1),SMOKE,.53+deep*.31,.42+Math.random()*.16,1.65,0,4);}
    else if(k.offroad&&!fast)puff(at,toss(k,.4,r()*4,2+Math.random()*2.4),grit[Math.random()<.5?0:1],.2,.5,.2,DOT);
    else if(fast){const b=2.5*fit,o=s*.33*fit,x=k.x-Math.sin(k.a)*b+Math.cos(k.a)*o,z=k.z-Math.cos(k.a)*b-Math.sin(k.a)*o;puff([x,H(x,z)+.62*fit+r()*.2,z],toss(k,.62,r()*4.5,.4+r()*3,Math.max(0,16-k.v)),big?SPARK:BLUE,.71,.26,0,LINE,8);}
    else{const b=2.1*fit,o=s*.33*fit,x=k.x-Math.sin(k.a)*b+Math.cos(k.a)*o,z=k.z-Math.cos(k.a)*b-Math.sin(k.a)*o;puff([x,H(x,z)+.6*fit,z],toss(k,1,r()*.3,.5+Math.random()*.4,.5),SMOKE,.2,.7,1.6);}
  }
  // 벽에 부딪힌 쪽에서 불똥과 먼지가 튄다. 벽은 길 가운데에서 카트 쪽으로 더 나간 곳에 있다
  if(k.hit>bumped+.02&&!calm){let p=track.nodes[0],best=1e9;for(const q of track.nodes){const d=(q.x-k.x)**2+(q.z-k.z)**2;if(d<best){best=d;p=q;}}
    const o=Math.sign((k.x-p.x)*Math.cos(p.a)-(k.z-p.z)*Math.sin(p.a))||1,wx=Math.cos(p.a)*o,wz=-Math.sin(p.a)*o,fx=Math.sin(p.a),fz=Math.cos(p.a),x=k.x+wx*1.15,z=k.z+wz*1.15,y=H(x,z)+.7,n=8+Math.round(10*(k.jolt||0)),go=(a,b,up)=>[fx*(k.v*.9-a)-wx*b,up,fz*(k.v*.9-a)-wz*b];
    for(let i=0;i<n;i++){const b=.9+Math.random()*1.3;puff([x-fx*b,y+r()*.5,z-fz*b],go(2+Math.random()*8,Math.random()*4-1.5,2.5+Math.random()*6),SPARK,.62,.32+Math.random()*.14,0,LINE);}
    for(let i=0;i<5;i++)puff([x-fx*i*.35,y-.35,z-fz*i*.35],go(Math.random()*3,Math.random()*1.5,.8+Math.random()*1.6),SMOKE,.5,.45,1.4);}
  bumped=k.hit;
}
// 부스터가 터질 때 바퀴 양옆으로 밀려나는 연기
function kickoff(k,big){for(let i=0;i<(big?14:7);i++){const s=i%2?1:-1,at=rear(k,s);at[1]+=.1;puff(at,toss(k,.7,s*(2+Math.random()*(big?6:3.5)),.4+Math.random()*1.2,Math.random()*5),SMOKE,big?.66:.5,.38+Math.random()*.14,1.5);}}
function drift(dt){
  puffs.forEach((q,i)=>{
    q.life-=dt;if(q.life<=0){pSize[i]=0;pPos[i*3+1]=-99;return;}
    for(let j=0;j<3;j++){q.p[j]+=q.v[j]*dt;pPos[i*3+j]=q.p[j];q.v[j]*=1-dt*1.6;}
    const t=q.life/q.full;pSize[i]=q.size*fit*(1+q.grow*(1-t));pKind[i]=q.kind+q.ink07;pSpin[i]=q.spin+(1-t)*.5*Math.sign(q.spin);for(let j=0;j<3;j++)pGo[i*3+j]=q.v[j]-kartGo[j];pCol.set([...q.c,q.kind>1?Math.min(1,t*2):Math.min(.86,t*1.9)],i*4);
  });
  for(const n of ['position','tint','size','kind','spin','go'])pGeo.attributes[n].needsUpdate=true;
}
// 부스터를 켜는 순간 바닥에 퍼지는 붓 동그라미, 배기구에서 번쩍이는 별, 불꽃 둘레의 빛
const swirl=paint(512,512,(g)=>{g.translate(256,256);g.strokeStyle='#fff';for(let i=0;i<20;i++){const R=206+i*1.9,dry=Math.abs(Math.sin(i*7.3)),a=.25+dry*.5+i*.012,l=TAU*(.7+.24*Math.abs(Math.sin(i*3.1)));g.globalAlpha=.45+.55*Math.sin((i+1)/21*Math.PI);g.lineWidth=1.5+2.2*Math.abs(Math.sin(i*5.7));g.beginPath();g.arc(0,0,R,a,a+l);g.stroke();}}),halo=paint(128,128,(g)=>{const s=g.createRadialGradient(64,64,2,64,64,62);s.addColorStop(0,'#ffffffcc');s.addColorStop(.3,'#ffffff55');s.addColorStop(1,'#ffffff00');g.fillStyle=s;g.fillRect(0,0,128,128);});
yield;
const burst=new T.Mesh(new T.PlaneGeometry(1,1).rotateX(-Math.PI/2),new T.MeshBasicMaterial({map:swirl,transparent:true,depthWrite:false,side:T.DoubleSide,fog:false,toneMapped:false,polygonOffset:true,polygonOffsetFactor:-6,polygonOffsetUnits:-40})),shine=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:halo,transparent:true,depthWrite:false,depthTest:false,blending:T.AdditiveBlending,fog:false,toneMapped:false}));
const pop=paint(256,256,(g)=>{g.translate(128,128);for(const [R,q,a] of [[122,.3,.35],[96,.34,1]]){g.globalAlpha=a;g.fillStyle='#fff';g.beginPath();for(let i=0;i<16;i++){const l=i%2?R*q:R*(i%4?.66:1);g.lineTo(Math.cos(i/16*TAU)*l,Math.sin(i/16*TAU)*l);}g.closePath();g.fill();}});
yield;
const star=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:pop,transparent:true,depthWrite:false,depthTest:false,fog:false,toneMapped:false}));star.visible=false;star.renderOrder=2.5;scene.add(star);
// 부스터 중 뒷등에서 이어지는 붉은 빛줄기
const TAIL=22,tailPos=new Float32Array(TAIL*2*6),tailCol=new Float32Array(TAIL*2*8),tailIx=[],tailGeo=new T.BufferGeometry(),tails=[];
for(let s=0;s<2;s++)for(let i=0;i<TAIL-1;i++){const a=(s*TAIL+i)*2;tailIx.push(a,a+1,a+2,a+1,a+3,a+2);}
for(let s=0;s<2;s++)for(let i=0;i<TAIL;i++)for(let j=0;j<2;j++)tailCol.set([.86,.1,.1,.85*(1-i/(TAIL-1))**1.2],((s*TAIL+i)*2+j)*4);
tailGeo.setAttribute('position',new T.BufferAttribute(tailPos,3));tailGeo.setAttribute('color',new T.BufferAttribute(tailCol,4));tailGeo.setIndex(tailIx);
const tail=new T.Mesh(tailGeo,new T.MeshBasicMaterial({vertexColors:true,transparent:true,depthWrite:false,side:T.DoubleSide,toneMapped:false}));tail.frustumCulled=false;tail.visible=false;tail.renderOrder=3;scene.add(tail);
function trail(k,on){
  if(!on){tails.length=0;tail.visible=false;return;}
  kart.body.updateWorldMatrix(true,false);const now=[1,-1].map(s=>new T.Vector3(s*.95,.9,-1.86).applyMatrix4(kart.body.matrixWorld));
  if(!tails.length||now[0].distanceTo(tails[0][0])>.55){tails.unshift(now);if(tails.length>TAIL)tails.pop();}
  for(let s=0;s<2;s++)for(let i=0;i<TAIL;i++){const p=i?tails[Math.min(i,tails.length-1)][s]:now[s],thin=.166*(1-i/TAIL)**.81,x=Math.cos(yaw)*thin,z=-Math.sin(yaw)*thin,at=(s*TAIL+i)*6;tailPos.set([p.x+x,p.y,p.z+z,p.x-x,p.y,p.z-z],at);}
  tailGeo.attributes.position.needsUpdate=true;tail.visible=true;
}
burst.visible=shine.visible=false;burst.renderOrder=2;shine.renderOrder=5;burst.rotation.order='YXZ';scene.add(burst,shine);let ringAge=1;
// RGBA 무늬는 코스 생성 때 한 번만 그린다. 좌표계는 중앙 (0,0), 모서리 (±1,±1).
function* flareArt07(paint,list){
  const art={}, {abs,atan2,ceil,cos,exp,floor,hypot,max,min,PI,pow,sin,sqrt}=Math,TAU=2*PI;
  const sat=x=>min(1,max(0,x)),smooth=(a,b,x)=>{const u=sat((x-a)/(b-a));return u*u*(3-2*u)};
  const gauss=x=>exp(-x*x),line=(v,w,a)=>1-smooth(w-a,w+a,abs(v));
  function tile(name,w,h,sample,options={}){
    const texture=paint(w,h,ctx=>{
      const img=ctx.createImageData(w,h),d=img.data;
      for(let j=0,i=0;j<h;j++)for(let k=0;k<w;k++,i+=4){
        const x=(k+.5)*2/w-1,y=(j+.5)*2/h-1;
        const v=sample(x,y);
        d[i]=v[0];d[i+1]=v[1];d[i+2]=v[2];d[i+3]=sat(v[3])*255;
      }
      ctx.putImageData(img,0,0);
    },options);
    texture.name='Inn07/'+name;art[name]=texture;
  }
  const api={tile,abs,atan2,ceil,cos,exp,floor,hypot,max,min,PI,pow,sin,sqrt,TAU,sat,smooth,gauss,line};
  for(const fn of list)yield* fn(api);
  return art;
}
function flareSwap07(dst,src){
  dst.image=src.image;dst.name=src.name;dst.needsUpdate=true;src.dispose?.();
}

// 두 배기구의 기존 입체 화염을 사용한다. 냉색 순간 부스터와 온색 일반·출발 부스터.
function* art_jet({tile,abs,gauss,hypot,smooth}){
  tile('jet_bloom',256,256,(x,y)=>{
    const u=abs(x),r=hypot(x,y);
    const body=gauss(hypot((u-.168)/.244,y/.29)),wash=gauss(r/.61);
    const lens=.42*gauss(y/.026)*gauss(x/.59);
    return [255,255,255,(.58*body+.42*wash+lens)*smooth(1,.8,r)];
  });
  yield;
  tile('jet_streak',192,192,(x,y)=>{
    const u=abs(y),a=(x+1)*.5;
    const tip=gauss(hypot(x-.61,y)/.124),hot=gauss(y/(.014+.062*a));
    return [255,255,255,smooth(-.94,.23,x)*smooth(.856,.62,x)*(hot+.42*gauss(u/.14)+tip)];
  },{plain:true});
  yield;
}
function init_jet(f){
  flareSwap07(f.shine.material.map,f.art.jet_bloom);
  f.pMat.uniforms.innStreak={value:f.art.jet_streak};
  const nozzle=f.kart.body.children.filter(m=>m.material?.isShaderMaterial&&m.material.uniforms.seed&&m.material.uniforms.c3);
  if(nozzle.length!==2)throw Error('07 배기구 모형이 달라졌습니다.');
  for(const m of nozzle){
    const g=m.material;
    g.vertexShader=`uniform float time,seed;
      varying float t;
      varying vec3 n,e;
      void main(){
        vec3 p=position;t=clamp(-p.z,0.,1.);
        float a=t*16.-time*33.+seed;
        p.xy*=1.03+t*.27+t*(.095*sin(a)+.055*sin(1.6*a));
        p.x+=t*t*(.031*sin(a)+.013*sin(a*1.33));
        p.y+=t*t*(.036*sin(a*.75)+.015*cos(a));
        p.z*=1.16+.042*sin(time*31.+seed);
        vec4 v=modelViewMatrix*vec4(p,1.);
        n=normalMatrix*normal;e=-v.xyz;gl_Position=projectionMatrix*v;
      }`;
    g.fragmentShader=`uniform vec3 c0,c1,c2,c3;
      uniform float time,seed;
      varying float t;
      varying vec3 n,e;
      void main(){
        float f=abs(dot(normalize(n),normalize(e)));
        float ring=.5+.5*cos(22.*t-32.*time+seed);
        float h=clamp(f*(1.18-.68*t)+.07*ring-.07*t,0.,1.);
        vec3 edge=mix(c3,c2,smoothstep(.025,.21,h));
        vec3 core=mix(c1,c0,smoothstep(.34,.56,h));
        vec3 col=mix(edge,core,smoothstep(.19,.34,h));
        col+=vec3(.115,.155,.21)*pow(ring,5.)*smoothstep(.16,.65,h);
        float alpha=(.32+.68*smoothstep(0.,.16,h))*(1.-smoothstep(.77,1.,t));
        gl_FragColor=vec4(col,alpha);
      }`;
    g.name='Inn07/jet';g.needsUpdate=true;
  }
}

// 출발의 파문. 게임이 정하는 바닥의 기울기, 회전, 반경, 소멸 시간을 따른다.
function* art_pulse({tile,hypot,abs,atan2,TAU,PI,sin,cos,pow,min,max,sat,line,gauss,smooth}){
  tile('pulse_orbit',512,512,(x,y)=>{
    const r=hypot(x,y),a=atan2(y,x),sw=cos(3*a-.55),b=sin(6*a+.65);
    const main=line(r-.839,.014+.012*(.5+.5*sw),.005);
    const edge=line(r-.936,.006,.004)*smooth(-.36,.2,b);
    const chase=line(r-.744-.06*sin(a*3),.012,.005)*smooth(-.25,.8,cos(3*a+.3));
    const tip=abs(sin(a*4))*.15+abs(r-.92)*.58;
    const glint=1-smooth(.022,.026,tip);
    const rad=.57*gauss((r-.838)/.074)+.27*gauss((r-.769)/.18);
    return [255,255,255,(main+.78*edge+chase+glint+rad)*smooth(1,.975,r)];
  });
  yield;
  tile('pulse_star',384,384,(x,y)=>{
    const X=abs(x),Y=abs(y),r=hypot(x,y);
    const ray=(u,v,w,h)=>1-smooth(.96,1.04,Math.sqrt(u/w)+Math.sqrt(v/h));
    const core=ray(X,Y,.975,.82),fork=ray(abs(x-y)*.707,abs(x+y)*.707,.49,.45);
    const halo=gauss(r/.3),lens=gauss(Y/.025)*gauss(X/.61);
    let motes=0;
    for(const [u,v,s] of [[-.52,-.26,.122],[.39,-.39,.098],[.51,.21,.127],[-.36,.31,.069]]){
      motes+=ray(abs(x-u),abs(y-v),s*.73,s);
    }
    return [255,255,255,smooth(1,.92,r)*(core+.81*fork+.75*halo+.73*lens+motes)];
  });
  yield;
}
function init_pulse(f){
  flareSwap07(f.burst.material.map,f.art.pulse_orbit);
  flareSwap07(f.star.material.map,f.art.pulse_star);
}

// 같은 두 뒷등, 같은 22개 지점 위에 흰 중심과 산호색 가장자리를 그린다.
function* art_ribbon({tile,abs,gauss,smooth,sat}){
  tile('ribbon',128,256,(x,y)=>{
    const u=abs(x),t=(1-y)*.5;
    const core=gauss(u/.245),glow=gauss(u/.68),rim=gauss((u-.68)/.071);
    const alpha=(core+.63*glow+.36*rim)*smooth(1,.86,u);
    return [255,52+67*(1-t)+core*153,65+54*t+core*164,alpha];
  });
  yield;
}
function init_ribbon(f){
  const {T,tailGeo,tail,TAIL,tailCol,art}=f;
  const uv=new Float32Array(2*TAIL*2*2);
  for(let i=0;i<4*TAIL;i++){
    const s=(i>>1)%TAIL/(TAIL-1);
    uv[i*2]=i%2;uv[i*2+1]=s;
    tailCol.set([1,1,1,.99*(1-s)**.87],i*4);
  }
  tailGeo.setAttribute('uv',new T.BufferAttribute(uv,2));
  tail.material.map=art.ribbon;tail.material.needsUpdate=true;
}

// 미끄러질 때만 변경한다. 정차 연기, 급출발 연기, 벽에 부딪힐 때의 먼지는 기존 그림을 쓴다.
function* art_drift({tile,hypot,min,max,floor,abs,gauss,sat,sin,cos,atan2,smooth}){
  const lobes=[
    [[-.34,.17,.315],[-.1,.29,.371],[.22,.17,.359],[.38,-.025,.287],[.06,-.187,.409],[-.25,-.2,.322],[-.48,-.02,.22]],
    [[-.29,.095,.38],[.03,.255,.417],[.34,.064,.304],[.305,-.21,.317],[-.065,-.275,.386],[-.392,-.22,.298]]
  ];
  tile('drift_mist',512,256,(a,b)=>{
    const i=a>0?1:0,x=2*a+(i?-1:1),y=b,d=hypot(x,y);
    let fog=1,light=1;
    for(const [u,v,r] of lobes[i]){
      fog=min(fog,hypot(x-u,y-v)-r);
      light=min(light,hypot(x-u+.036,y-v+.072)-r*.9);
    }
    const curl=hypot(x+.025,y+.012)-.533-.057*sin(atan2(y,x)*3+i*2);
    const rim=gauss((fog+.026)/.045),lit=smooth(.023,-.16,light),white=sat(lit+.56*rim);
    const body=smooth(.049,-.07,fog)*(.48+.24*white+.09*y);
    const stroke=gauss((curl-.195)/.022)*smooth(.12,.55,x*(i?1:-1));
    const alpha=(body+.26*rim+.52*stroke+.13*gauss(d/.77))*smooth(.978,.76,d);
    return [144+111*white,215+40*white,255,alpha];
  },{plain:true});
  yield;
  tile('drift_spark',192,192,(x,y)=>{
    const v=abs(y),a=sat((x+.925)/1.54),d=hypot(x-.52,y);
    const width=.014+.092*a;
    const hot=smooth(width+.014,width-.009,v)*smooth(-.94,.08,x)*smooth(.765,.56,x);
    const flare=gauss(d/.19),ray=gauss((x-.52)/.024)*gauss(v/.25),core=gauss(v/(.016+.034*a));
    const q=sat(.92*core+.96*flare+.9*ray);
    return [255,150+105*q,27+205*q,sat(hot+.56*flare+.86*ray+.49*gauss(v/.16)*gauss((x-.31)/.54))*smooth(.97,.81,hypot(x,y))];
  },{plain:true});
  yield;
}
function init_drift(f){
  const u=f.pMat.uniforms;
  u.innMist={value:f.art.drift_mist};u.innSpark={value:f.art.drift_spark};
}

// 원래 노면에 밀착되는 연속 UV를 유지하는 반복형 트레드.
function* art_skid({tile,abs,cos,PI,sin,gauss,smooth,line}){
  tile('skid',128,256,(x,y)=>{
    const u=abs(x),side=1-smooth(.85,.98,u);
    const groove=gauss((u-.535)/.062),center=gauss(u/.08);
    const tooth=smooth(.89,.99,cos(PI*9*y-6.5*u))*(.3+.7*u);
    const grit=.037*sin(138*x+2*sin(11*PI*y))+.024*cos(295*x+sin(17*PI*y));
    const rim=gauss((u-.818)/.061);
    return [24+23*rim,27+62*rim,57+86*rim,side*(.73+grit-.18*groove-.12*center-.085*tooth)];
  },{repeat:true});
  yield;
}
function init_skid(f){flareSwap07(f.brush,f.art.skid);}

const INN_FX07=yield* flareArt07(paint,[art_jet,art_pulse,art_ribbon,art_drift,art_skid]);
for(const use of [init_jet,init_pulse,init_ribbon,init_drift,init_skid])use({art:INN_FX07,T,kart,brush,tail,tailCol,TAIL,tailGeo,burst,star,shine,pMat});


// ---- 결과 화면의 무대: 카트를 세워 두고 손님들이 둘러선다 ----
// 카트: 길 위 자리(along, side). 카메라: 카트 앞에서 돌아간 각(az), 거리, 높이, 보는 높이, 화면에서 밀어 둘 만큼(ox, oy).
// 손님: [나올 수 있는 이름들, 화면 오른쪽으로, 카메라 쪽으로, 크기, 카메라 쪽에서 더 돌린 각]. best는 새 기록일 때
const AZ=-.86,CAMERA={along:-4.6,side:.4,az:AZ,d:11.4,h:1.95,look:2.35,fov:38,ox:.17,oy:.05,steer:.4},TALL=['sunflower','puru','solpangu','danhong'],SMALL=['hamster','bami','acorn'],MIDDLE=['ginkgo','todok','lily'],FRONT=['duck','chamusae','peach'];
const STAGES={
  result:{...CAMERA,bits:60,hop:.24,cheer:[1,0],guests:[[TALL,-2.15,-2.6,1.15,.12],[SMALL,1.25,-2.8,1.12,0],[MIDDLE,2.4,-1.8,1.08,-.1],[FRONT,2.85,.05,.95,-.25]]},
  best:{...CAMERA,bits:240,hop:.42,cheer:[1,1],guests:[[TALL,-2.25,-2.55,1.15,.12],[SMALL,1.3,-2.8,1.12,-.05],[MIDDLE,2.45,-1.8,1.08,-.12],[FRONT,2.85,.05,.95,-.25]]}};
yield .96;
const deck=window.createParty({env,az:AZ});yield;scene.add(deck.group);
let since=0; // 무대가 열린 뒤 흐른 시간
const party=new T.Group(),members={},setups={};party.visible=false;scene.add(party);let acting='';
function setup(name){
  const S=STAGES[name],q=window.Race.pointAt(track,(S.along+track.length)%track.length,S.side),k=Object.assign(window.Race.newKart(track,0),{x:q.x,z:q.z,a:q.a,way:q.a}),look=k.a+S.az,c=Math.cos(look),n=Math.sin(look),y=H(k.x,k.z)+.08;
  deck.group.position.set(k.x,y,k.z);deck.group.rotation.y=k.a;
  return {k,look,floor:y+deck.TOP,at:S.guests.map(([pool,x,z,size,turn])=>({who:pool[Math.random()*pool.length|0],size,x:k.x+x*c+z*n,y:y+deck.TOP,z:k.z-x*n+z*c,turn:look+turn}))};
}
function seat(name){
  acting=name;resizeKart(name?1:SIZE);party.visible=deck.group.visible=!!name;if(!name)return;since=0;const s=setups[name]=setup(name);launch(s,name);for(const n in members)members[n].root.visible=false;
  for(const g of s.at){const m=members[g.who]||(members[g.who]=crowd.guest(g.who));if(!m.root.parent){cast(m.root);party.add(m.root);}m.root.visible=true;m.root.position.set(g.x,g.y,g.z);m.root.rotation.set(0,g.turn,0);m.root.scale.setScalar(g.size);}
  tracks=null;skidPos.fill(0);skid.attributes.position.needsUpdate=true;trail(s.k,false);for(const q of puffs)q.life=0;
}
// 꽃가루: 새 기록이면 대포 두 대가 쏘아 올리고, 그 뒤로는 하늘에서 천천히 내린다
const BITS=240,confetti=new T.InstancedMesh(new T.PlaneGeometry(.11,.17),new T.MeshBasicMaterial({side:T.DoubleSide,toneMapped:false}),BITS),flakes=Array.from({length:BITS},()=>({x:0,y:0,z:0,u:0,v:0,w:0,s:1.1+Math.random()*1.2,p:Math.random()*TAU,wait:0}));
{const q=new T.Color();for(let i=0;i<BITS;i++)confetti.setColorAt(i,q.set(['#e2453f','#ffc83d','#ffffff','#ffc83d'][i%4]));}confetti.frustumCulled=false;confetti.visible=false;scene.add(confetti);
const FQ=new T.Quaternion(),FE=new T.Euler(),FM=new T.Matrix4(),FS=new T.Vector3(1,1,1),FP=new T.Vector3(),spread=a=>(Math.random()-.5)*a;
const above=f=>{f.x=spread(17);f.y=8.5+Math.random()*1.5;f.z=spread(13);f.u=f.v=f.w=0;};
function launch(s,name){
  const c=Math.cos(s.k.a),n=Math.sin(s.k.a),turn=(x,z)=>[x*c+z*n,-x*n+z*c];
  flakes.forEach((f,i)=>{if(name==='best'&&i<170){const m=deck.muzzles[i%2],p=turn(m.p[0],m.p[2]),d=turn(m.d[0],m.d[2]),v=8+Math.random()*9;f.x=p[0];f.y=m.p[1]+.4;f.z=p[1];f.u=d[0]*v+spread(5);f.v=v*.95+2;f.w=d[1]*v+spread(5);f.wait=1.02+Math.random()*.16;}else{above(f);f.wait=.5+Math.random()*4;}});
}
function act(dt){
  const S=STAGES[acting],s=setups[acting];since+=dt;const on=calm?1:clamp((since-.9)/.4);
  s.at.forEach((g,i)=>{const m=members[g.who],w=calm?0:Math.sin(time*(6+i%3)+i*1.7),up=Math.abs(w)*on;
    m.root.position.y=g.y+up*S.hop;m.root.rotation.z=w*.07*on;m.root.scale.set(g.size*(1.03-up*.04),g.size*(.96+up*.06),g.size*(1.03-up*.04));m.step(time,acting,i*1.73,on,calm);if(m.swing)m.swing.rotation.z=calm?0:Math.sin(time*6+i-.7)*.2;});
  deck.step(since,acting==='best',calm);confetti.visible=!calm;confetti.count=S.bits;
  if(confetti.visible){for(let i=0;i<S.bits;i++){const f=flakes[i];if(f.wait>0){f.wait-=dt;FM.makeScale(0,0,0);confetti.setMatrixAt(i,FM);continue;}
      const slow=Math.exp(-1.5*dt);f.u*=slow;f.w*=slow;f.v=Math.max(-f.s,(f.v-9*dt)*(f.v>0?Math.exp(-.9*dt):1));f.x+=f.u*dt;f.y+=f.v*dt;f.z+=f.w*dt;if(f.y<-.2)above(f);
      FP.set(s.k.x+f.x+Math.sin(time*1.3+f.p)*.35,s.floor-deck.TOP+f.y,s.k.z+f.z);confetti.setMatrixAt(i,FM.compose(FP,FQ.setFromEuler(FE.set(time*2.2+f.p,f.p*3,time*1.6+f.p)),FS));}confetti.instanceMatrix.needsUpdate=true;}
}
// ---- 시작 애니메이션 ----
// 끊지 않고 한 번에 찍는다: 코스 전체를 보고 내려온 뒤로는 다시 떠오르지 않고, 온천 다리 → 바위문 → 대숲 → 꽃밭 → 마을 길을 낮게 달려 카트를 한 바퀴 돌고 뒤에 앉는다.
const LK=new T.Vector3(),CF=new T.Vector3(),SKY=new T.Vector3(),MID=new T.Vector3(),smooth=x=>{x=clamp(x);return x*x*(3-2*x);};
// [때, 값]을 꺾이는 곳 없이 잇는다. 값이 지나치게 넘어가지 않고, 끝에서는 멈춘다.
function keys(K){
  const n=K.length,d=K.slice(1).map((k,i)=>(k[1]-K[i][1])/(k[0]-K[i][0])),m=K.map((k,i)=>i===0?d[0]:i===n-1?0:d[i-1]*d[i]<=0?0:2*d[i-1]*d[i]/(d[i-1]+d[i]));
  return x=>{if(x<=K[0][0])return K[0][1]+(x-K[0][0])*m[0];if(x>=K[n-1][0])return K[n-1][1];let i=0;while(x>K[i+1][0])i++;const h=K[i+1][0]-K[i][0],u=(x-K[i][0])/h,v=1-u;return K[i][1]*(1+2*u)*v*v+m[i]*h*u*v*v+K[i+1][1]*u*u*(3-2*u)-m[i+1]*h*u*u*v;};
}
const DIVE=.6,ROUND=8.6,TURN=3.75,END=ROUND+TURN,KART=track.length-7,
  // 드론이 때마다 있는 길 위의 거리(m), 거리마다의 높이와 굽이를 크게 도는 정도, 앞을 보는 거리
  RUN=keys([[DIVE,160],[2.0,280],[3.8,480],[5.0,605],[6.2,730],[7.4,852],[8.4,948],[9.2,KART-15],[9.95,KART-9]]),
  HIGH=keys([[250,15],[300,10],[380,6],[458,4.8],[700,4.6],[930,4.4],[985,3.4],[KART-9,1.7]]),
  WIDE=keys([[280,8],[440,6.5],[490,6],[600,7],[900,7],[960,4],[985,2]]),
  AHEAD=keys([[280,46],[460,40],[900,42],[KART-9,14]]),
  // 카트를 도는 각도(뒤 0, 왼쪽 90, 앞 180, 오른쪽 270), 떨어진 거리, 높이, 화각. 0은 다가온 때, 1은 뒤에 앉은 때
  SPIN=keys([[0,0],[.1,10],[.2,40],[.34,94],[.53,176],[.74,270],[.9,336],[1,360]]),FAR=keys([[0,9],[.32,5.5],[.53,5.3],[.76,6],[1,BACK]]),
  LIFT=keys([[0,1.6],[.32,1.15],[.53,1.05],[.72,1.2],[.86,2],[1,UP]]),LENS=keys([[0,57],[.32,44],[.53,40],[.76,46],[1,58]]),STEER=keys([[0,0],[.2,.7],[.42,-.7],[.6,.5],[.8,0]]);
// 급한 굽이도 부드럽게 돌도록 앞뒤 길을 고르게 섞은 자리. gap이 클수록 넓게 돈다
function glide(o,along,up,gap){o.set(0,0,0);for(let i=-5;i<=5;i++){const p=window.Race.pointAt(track,along+i*gap*.8);o.x+=p.x/11;o.z+=p.z/11;o.y+=(H(p.x,p.z)+up)/11;}return o;}
let wide=1;
// 그림자 상자. 높이 뜰수록 넓게 잡는다
function reach(n){if(Math.abs(n-wide)<.02)return;wide=n;const b=BOX*n;Object.assign(sun.shadow.camera,{left:-b,right:b,top:b,bottom:-b,far:95+95*n});sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.06*n;}
// t초의 카트 모습: 드론이 도는 동안 바퀴를 돌려 보고, 뒤쪽을 지날 때 불꽃을 한 번 뿜는다
const BLOW=.72,PUFF=.93;
function act1(k,t){const o=Object.create(k),u=(t-ROUND)/TURN;if(u>0){o.steer=STEER(u);o.gaze=0;if(u>BLOW&&u<PUFF)o.start=1;}return o;}
// t초의 카메라. 뒤따르는 카메라가 이미 놓인 자리(cam)를 마지막 자리로 쓴다
function shoot(k,t){
  const homeFov=cam.fov,u=clamp((t-ROUND)/TURN),w=smooth((t-ROUND)/1.2),tall=cam.aspect<1;SKY.copy(cam.position);
  const F=[Math.sin(k.a),Math.cos(k.a)],L=[Math.cos(k.a),-Math.sin(k.a)],g=H(k.x,k.z)+.1,spot=(o,f,l,h)=>o.set(k.x+F[0]*f+L[0]*l,g+h,k.z+F[1]*f+L[1]*l);
  let bank=0,lens=0;
  if(w<1){
    const s=clamp((t-DIVE)/1.9),e=s*s*s*(s*(6*s-15)+10),along=RUN(t),turn=x=>window.Race.pointAt(track,x).a;
    glide(CF,along,HIGH(along),WIDE(along));CF.lerp(MID.set(-34+16*t,212-7*t,-158+10*t),1-e);
    const ahead=AHEAD(along);glide(LK,along+ahead,2.6,Math.max(4,WIDE(along)));LK.lerp(spot(MID,0,0,.9),smooth((along-900)/90));LK.lerp(MID.set(-14+8*t,0,92),1-e);
    for(let i=0;i<5;i++){const d=turn(along+20+i*12)-turn(along-12+i*12);bank+=Math.atan2(Math.sin(d),Math.cos(d))/5;}
    bank=clamp(bank,-.7,.7)*.24*e*(1-smooth((along-930)/50))*(1-w);lens=mix(tall?74:48,tall?78:64,e);cam.position.copy(CF);
  }
  if(w>0){
    const a=SPIN(u)*Math.PI/180,r=FAR(u),sit=smooth((u-.7)/.3);spot(CF,-Math.cos(a)*r,Math.sin(a)*r,LIFT(u)).lerp(SKY,smooth((u-.86)/.14));
    spot(MID,.25,0,1.4+.06*Math.cos(a)).lerp(SKY.set(k.x+F[0]*5,lift+AIM,k.z+F[1]*5),sit);const zoom=mix(LENS(u)*(tall?1.4:1),homeFov,sit);
    if(w<1){cam.position.lerp(CF,w);LK.lerp(MID,w);lens=mix(lens,zoom,w);}else{cam.position.copy(CF);LK.copy(MID);lens=zoom;}
  }
  cam.fov=lens;cam.up.set(0,1,0);cam.lookAt(LK);cam.rotateZ(bank);
  const y=cam.position.y-H(cam.position.x,cam.position.z),up=clamp((y-6)/34),top=clamp((y-60)/110);cam.reach=1+up*2+top*1.6;reach(1+up*1.7+top*2.9);
}
// 카트 곁을 도는 동안에는 그림자 상자를 카트 둘레에 둔다
const around=t=>smooth((t-ROUND)/.7)*(1-smooth((t-END+.7)/.7));
// ---- 카메라 ----
let follow=1,pull=0,boosting=0,yaw=0,fov=62,lift=0,shake=0,time=0,w=1,h=1,spin=0;
const INNER=10.2; // 카메라가 길 가운데에서 벗어나는 거리. 여기부터 천천히 눌러 11.7m를 넘지 않는다
function snap(k){pull=0;yaw=k.a;lift=H(k.x,k.z);tracks=null;skidPos.fill(0);skid.attributes.position.needsUpdate=true;}
// 놀이 칸의 크기에 맞춘다. 창을 통째로 키워 보여 주면(scaleDialog) 화면에 보이는 크기만큼 촘촘하게 그린다.
// sharp: 화면의 화소를 얼마나 채워 그리는지. 1이면 화면이 보여 줄 수 있는 만큼 선명하다. 기기의 힘을 재서 정한다(tune).
const LOW=.65,MOST=4.2e6;let sharp=.8,native=1;
function resize(width=w,height=h){
  w=Math.max(1,width);h=Math.max(1,height);const drawn=canvas.getBoundingClientRect().width/canvas.offsetWidth||1;
  native=Math.min((devicePixelRatio||1)*drawn,Math.sqrt(MOST/w/h));renderer.setPixelRatio(native*sharp);renderer.setSize(w,h,false);cam.aspect=w/h;
}
resize();
// 멀리 있는 풍경은 색을 조금 가라앉혀 카트와 앞길이 먼저 눈에 들어오게 한다
for(const q of [kart.root,ghost.root])q.traverse(o=>{for(const m of [o.material].flat())if(m)m.userData.far=true;});
const clear={value:1};
// 그림자는 두 장으로 나눈다. 풍경의 그림자는 거의 움직이지 않아 세 장면에 한 번만 새로 만들고, 카트의 그림자는 작은 그림에 매번 만든다.
const SPOT=384,NEAR=3.9,spot=new T.DirectionalLight(),shadows=renderer.shadowMap,bake=shadows.render,own={shadeOn:{value:true},kartShade:{value:null},kartSize:{value:new T.Vector3(1,1,1)},kartAt:{value:new T.Vector3(9,9,9)}},REL=new T.Matrix4();
spot.castShadow=true;Object.assign(spot.shadow.camera,{left:-NEAR,right:NEAR,top:NEAR,bottom:-NEAR,near:10,far:190});spot.shadow.mapSize.set(SPOT,SPOT);
let fresh=true,beat=0;
// 그림자에는 속모양이 보이지 않으니 5cm보다 잔 굴곡은 뭉쳐서 그린다
const plain=new WeakMap(),lump=g=>{let q=plain.get(g);if(q)return q;const p=g.attributes.position,ix=g.index,n=ix?ix.count:p.count,seen=new Map(),at=[],pos=[],index=[];
  for(let i=0;i<p.count;i++){const v=[p.getX(i),p.getY(i),p.getZ(i)],key=v.map(x=>Math.round(x/.05)).join();let k=seen.get(key);if(k===undefined){seen.set(key,k=pos.length/3);pos.push(...v);}at.push(k);}
  for(let i=0;i<n;i+=3){const [a,b,c]=[0,1,2].map(j=>at[ix?ix.getX(i+j):i+j]);if(a!==b&&b!==c&&a!==c)index.push(a,b,c);}
  q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(pos,3));q.setIndex(index);q.boundingSphere=g.boundingSphere;plain.set(g,q);return q;};
// 그림자를 그리는 재질은 세 가지로 고정한다. three.js의 기본 재질 하나를 돌려쓰면 그리는 순서에 따라 달리는 도중에 새로 만들어 멈칫한다.
const flatten=()=>Object.defineProperty(new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}),'map',{get:()=>null,set(){}}),casts=[flatten(),flatten(),flatten()];
const cast=root=>root.traverse(o=>{if(o.isMesh)o.customDepthMaterial=casts[o.isInstancedMesh?o.instanceColor?2:1:0];});
shadows.render=(lights,s,c)=>{
  if(dark||!lights.length)return;
  if(fresh){const was=kart.root.visible;kart.root.visible=false;bake(lights,s,c);kart.root.visible=was;fresh=false;}
  const real=[];cast(kart.root);kart.root.traverse(o=>{if(o.isMesh&&o.castShadow&&!o.isInstancedMesh){real.push(o,o.geometry);o.geometry=lump(o.geometry);}});
  bake([spot],kart.root,c);for(let i=0;i<real.length;i+=2)real[i].geometry=real[i+1];REL.copy(sun.shadow.matrix).invert().premultiply(spot.shadow.matrix);const e=REL.elements;
  own.kartShade.value=spot.shadow.map.texture;own.kartSize.value.set(e[0],e[5],e[10]);own.kartAt.value.set(e[12],e[13],e[14]);
};
// 그림자 가장자리는 열여섯 번 재어 부드럽게 만든다. 둘레 여섯 곳이 모두 볕이거나 모두 그늘이면 더 재지 않는다. 겉모습은 같고 계산은 훨씬 적다.
const SHADE=`#include <shadowmap_pars_fragment>
uniform bool shadeOn;uniform sampler2D kartShade;uniform vec3 kartSize,kartAt;
#if defined(USE_SHADOWMAP)&&NUM_DIR_LIGHT_SHADOWS>0
float quickShadow(sampler2D m,vec2 size,float power,float bias,float radius,vec4 at){
  if(!shadeOn)return 1.;vec3 p=at.xyz/at.w;p.z+=bias;if(p.x<0.||p.x>1.||p.y<0.||p.y>1.||p.z>1.)return 1.;
  vec3 k=p*kartSize+kartAt;float own=k.x>0.&&k.x<1.&&k.y>0.&&k.y<1.?getShadow(kartShade,vec2(KART_MAP),power,0.,radius,vec4(k,1.)):1.;
  vec2 t=1./size,o=p.xy-fract(p.xy*size+.5)*t;
  float n=texture2DCompare(m,o-t,p.z)+texture2DCompare(m,o+vec2(2.,-1.)*t,p.z)+texture2DCompare(m,o+vec2(-1.,2.)*t,p.z)+texture2DCompare(m,o+2.*t,p.z)+texture2DCompare(m,o,p.z)+texture2DCompare(m,o+t,p.z);
  return min(own,n<.5?1.-power:n>5.5?1.:getShadow(m,size,power,bias,radius,at));
}
#define getShadow quickShadow
#endif`.replace('KART_MAP',SPOT+'.');
yield;
scene.traverse(o=>{for(const m of [o.material].flat())if(m&&m.fog&&!m.isShaderMaterial&&!m.userData.far){m.userData.far=true;const was=m.onBeforeCompile,key='far'+m.customProgramCacheKey();
  m.onBeforeCompile=(q,g)=>{was.call(m,q,g);q.uniforms.clear=clear;Object.assign(q.uniforms,own);q.fragmentShader='uniform float clear;\n'+q.fragmentShader.replace('#include <shadowmap_pars_fragment>',SHADE).replace('#include <fog_fragment>','#ifdef USE_FOG\n{vec3 c=gl_FragColor.rgb;gl_FragColor.rgb=mix(c,vec3(dot(c,vec3(.3,.59,.11)))*1.03,mix(.12,.4,smoothstep(13.,75.,vFogDepth/clear)));}\n#endif\n#include <fog_fragment>');};m.customProgramCacheKey=()=>key;}});
const X=new T.Vector3(),Y=new T.Vector3(),C=new T.Vector3();
cam.shade={c:new T.Vector3(),u:new T.Vector3(),v:new T.Vector3(),b:BOX}; // 그림자 상자의 가운데, 두 축, 반 너비
cast(scene);
// 비치는 얇은 판은 앞뒤를 따로 그리지 않고 한 번에 그린다
scene.traverse(o=>{for(const m of [o.material].flat())if(m?.transparent&&m.side===T.DoubleSide&&(m.isMeshBasicMaterial||m.isMeshLambertMaterial))m.forceSinglePass=true;});
// 가까운 것부터 그려, 가려질 곳을 헛되이 칠하지 않게 한다. 하늘과 먼 산은 맨 나중이다.
scene.traverse(o=>{const g=o.geometry;if(!g)return;if(!g.boundingSphere)g.computeBoundingSphere();o.userData.rank=o.renderOrder<0?9+o.renderOrder*-1:o.isInstancedMesh?1:g.boundingSphere.radius>38?3:2;});
for(const q of [kart.root,ghost.root])q.traverse(o=>{o.userData.rank=0;});
const deep=o=>o.z>1?-1:o.z; // 가운데가 카메라 뒤에 있는 것은 가장 가깝다
renderer.setOpaqueSort((a,b)=>(a.object.userData.rank||0)-(b.object.userData.rank||0)||deep(a)-deep(b)||a.id-b.id);
// 그림자를 끄고 켠다. 재질을 다시 만들지 않도록(몇 초 멈춘다) 값만 바꾼다.
let dark=false;
function shade(on){dark=!on;own.shadeOn.value=on;fresh=true;}
// ---- 기기의 힘에 맞추기 ----
// 한 장을 그리는 데 걸린 시간을 재서, 1초에 60장이 나오는 가장 선명한 크기를 고른다. ROOM은 한 장에 쓸 시간(ms)이다.
// 잴 때는 풍경의 그림자까지 새로 만드는 가장 무거운 장면으로 잰다(heavy). 가벼운 장면으로 재면 세 장에 한 장씩 늦어 버벅인다.
const ROOM=11.5,dot=new Uint8Array(4),wait=()=>gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,dot);
let base=2,spent=0,left=0,laps=[],told=null,pinned=false,heavy=false;
const area=()=>w*h*native*native; // 화면을 가득 채운 화소 수
function choose(cost,up){ // cost: 지금 크기로 한 장에 든 시간. 화소 수와 상관없이 드는 시간(base)은 빼고 본다
  const each=(cost-Math.min(base,cost*.6))/(area()*sharp*sharp),want=Math.sqrt(Math.max(ROOM-base,6)/each/area()),was=sharp;spent=cost;
  let next=clamp(want,LOW,1);if(want<LOW*.82){if(dark)next=.5;else{shade(false);next=Math.min(sharp,LOW);}}else if(up&&dark&&want>LOW*1.3)shade(true);
  if(next<sharp*.96||up&&(next>sharp*1.06||next===1&&sharp<1)){sharp=next;resize();}
  return sharp!==was;
}
yield;
window.kartDaylight?.({scene});
const parts=root=>{const out=[];root.traverse(o=>{if(o.isMesh||o.isPoints||o.isLine||o.isSprite)out.push(o);});return out;};
// 그래픽 장치가 맡은 일을 마칠 때까지 기다린다. 화면을 멈추지 않는다
function* settle(){const s=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);gl.flush();while(s&&gl.clientWaitSync(s,0,0)===gl.TIMEOUT_EXPIRED)yield null;gl.deleteSync(s);}
let quiet=false;
yield 1;
return {resize,H,snap,kart,ghost,scene,cam,renderer,filmLength:END,filmWarm:[ROUND+TURN*(BLOW+.03),ROUND+TURN*.4,0],diveAt:DIVE,blowAt:ROUND+TURN*BLOW,
  follow(m){follow=m;},dress:make.dress,
  // 로딩 막대 뒤에서 두 가지 크기로 그려 보고 시작할 크기를 정한다. 잴 때마다 앞의 일이 끝나기를 기다린다
  *tune(k){
    if(pinned)return;yield* settle();
    const cost=(q,n)=>{sharp=q;resize();this.draw(k,.001);wait();const t=performance.now();for(let i=0;i<n;i++){this.draw(k,.001);wait();}return (performance.now()-t)/n;};
    heavy=true;let first=cost(.55,1);yield .2;first=Math.min(first,cost(.55,1));yield .3;if(first>60){heavy=false;sharp=.5;spent=first;resize();return;} // 그래픽 장치가 없는 기기
    const n=first>25?3:6,a=cost(.55,n);yield .6;const b=cost(.95,n);yield .95;heavy=false;const each=Math.max(0,(b-a)/(.95**2-.55**2));
    base=clamp(b-each*.95**2,.5,b*.8);sharp=.95;choose(b,true);
  },
  // 달리는 도중에 네 장만 재서, 정말 그리기가 느릴 때만 크기를 바꾼다. 화면이 30장으로 묶인 기기에서는 화질을 깎지 않는다.
  check(up=false){if(pinned||left)return;left=5;laps=[];told=up;},
  light(){sun.castShadow=false;shade(false);sharp=LOW;pinned=true;resize();},
  pin(q=1){pinned=true;shade(true);sharp=q;resize();},
  // 로딩 막대 뒤에서 모든 것을 미리 준비해, 달리는 도중에 재질과 그림을 처음 올리느라 멈칫하지 않게 한다
  *warm(k){
    // 재질을 모두 그래픽 장치에 맡기고 다 만들 때까지 기다린다. 기다리지 않고 그리면 그 자리에서 몇 초씩 멈춘다
    const all=parts(scene),programs=renderer.info.programs,was=[],LAYER=9;
    for(const o of parts(kart.root)){lump(o.geometry);yield;}
    yield* settle();
    for(const [i,o] of all.entries()){renderer.compile(o,cam,scene);yield .15*(i+1)/all.length;}
    // 그림자 재질(casts)도 맡긴다. 그림자 그림판을 걸고 안개를 걷어야 그림자를 그릴 때와 같은 재질이 된다
    if(sun.castShadow){
      cam.layers.set(LAYER);sun.layers.enable(LAYER);fresh=true;renderer.render(scene,cam);cam.layers.set(0);yield;
      const fog=scene.fog;scene.fog=null;renderer.setRenderTarget(sun.shadow.map);
      for(const mat of casts){const o=all.find(o=>o.customDepthMaterial===mat);if(!o)continue;
        const like=o.isInstancedMesh?new T.InstancedMesh(o.geometry,mat,1):new T.Mesh(o.geometry,mat);like.instanceColor=o.instanceColor;
        for(mat.side of [T.BackSide,T.DoubleSide])renderer.compile(like,cam,scene);}
      renderer.setRenderTarget(null);scene.fog=fog;yield;
    }
    for(let left=programs.length;left;){left=programs.filter(p=>!p.isReady()).length;if(left){yield .15+.45*(1-left/programs.length);yield null;}}
    for(const p of [...programs]){p.getUniforms();p.getAttributes();yield;}
    yield .62;
    const maps=new Set(signal.maps);scene.traverse(o=>{for(const m of [o.material].flat())if(m)for(const v of [...Object.values(m),...Object.values(m.uniforms||{}).map(u=>u.value)])if(v?.isTexture)maps.add(v);});
    for(const m of maps){renderer.initTexture(m);yield;}
    yield .7;yield* settle();yield .72;
    // 모든 것을 몇 개씩 나눠 작게 한 번 그린다. 이번에 그릴 것만 켜진 층에 둔다
    renderer.setPixelRatio(.1);renderer.setSize(w,h,false);cam.whole=true;ghost.show(true);quiet=true;this.draw(k,.001,{ghostPose:{...k,x:k.x+9}});quiet=false;yield;
    scene.traverse(o=>{was.push([o,o.visible,o.frustumCulled,o.count,o.castShadow]);if(o.lit!==undefined){o.castShadow=true;o.lit=o.all=Math.max(1,o.all);}o.visible=true;o.frustumCulled=false;if(o.isInstancedMesh&&!o.count)o.count=1;if(o.isLight)o.layers.enable(LAYER);});
    cam.layers.set(LAYER);
    for(let i=0;i<all.length;i+=8){const some=all.slice(i,i+8);for(const o of some)o.layers.enable(LAYER);fresh=true;renderer.render(scene,cam);for(const o of some)o.layers.disable(LAYER);yield .74+.24*i/all.length;if(i%64===0)yield* settle();}
    cam.layers.set(0);for(const [o,v,f,n,c] of was){o.visible=v;o.frustumCulled=f;o.castShadow=c;if(o.isInstancedMesh)o.count=n;}
    cam.whole=false;ghost.show(false);fresh=true;resize();yield* settle();
  },
  // 다음 판을 위해 무대를 걷는다
  clear(){for(const n in setups)delete setups[n];if(acting)seat('');confetti.visible=false;party.visible=deck.group.visible=false;},
  destroy(){renderer.dispose();renderer.forceContextLoss();},
  draw(k,dt,{ghostPose=null,stage='',count=null,film=null}={}){
    let from=0;if(left){wait();from=performance.now();}
    time+=dt;signal.step(count,dt);
    if(stage!==acting){seat(stage);if(stage){yaw=setups[stage].look;pull=shake=0;}else{confetti.visible=false;fov=cam.aspect<1?76:58;snap(k);}}
    if(stage){k=setups[stage].k;k.y0=H(k.x,k.z);k.steer=STAGES[stage].steer+(calm?0:Math.sin(time*.7)*.2);const up=calm?1:clamp((since-.75)/.3),e=up*up*(3-2*up);k.cheer=STAGES[stage].cheer.map(v=>v*e);}const S=STAGES[stage];
    // 출발 전 잠깐 옆에서 비추다가 뒤로 돌아온다
    let shot=count===null||calm||stage||film!==null?0:clamp((-count-3.05)/1.15);shot*=shot*(3-2*shot);
    if(film!==null)k=act1(k,film);
    const big=k.boost>0||k.start>0,kind=big?2:k.mini>0?1:0,want=k.a;
    yaw+=wrap(want-yaw)*(1-Math.exp(-(k.drifting?3.1:4.4)*follow*dt)); // 카메라는 차 코를 조금 늦게 따라간다. 늦는 만큼 차체가 돌아가 보인다
    lift+=(H(k.x,k.z)-lift)*(1-Math.exp(-9*dt));
    const base=cam.aspect<1?76:58;fov+=((base+(calm||film!==null?0:big?17:kind?10:clamp(k.v/44)*4))-fov)*(1-Math.exp(-5*dt));
    if(k.hit>.25&&!calm)shake=Math.max(shake,.12+.5*(k.jolt??.8));shake*=Math.exp(-7*dt);
    if(kind>boosting){if(!calm&&film===null)pull=big?1.7:.8;ringAge=0;burst.material.color.set(big?'#ffdb66':'#78ecff');burst.rotation.y=Math.random()*TAU;if(!calm)kickoff(k,big);}boosting=kind;pull*=Math.exp(-2.1*dt);
    const back=BACK+pull+shot*.6,up=UP-shot*1.7,turn=yaw+shot*.95,jx=(Math.random()-.5)*shake,jy=(Math.random()-.5)*shake;
    let cx=k.x-Math.sin(turn)*back,cz=k.z-Math.cos(turn)*back;const on=5;
    // 벽 곁에서 꺾어도 카메라는 울타리를 넘지 않는다. 넘어가면 울타리와 손님이 카트를 가린다.
    if(film===null&&!stage){const at=window.Race.locate(track,cx,cz),far=Math.abs(at.side);if(far>INNER){const cut=(far-INNER-1.5*(1-Math.exp((INNER-far)/1.5)))*Math.sign(at.side);cx-=Math.cos(at.a)*cut;cz+=Math.sin(at.a)*cut;}}
    cam.position.set(cx+jx,Math.max(lift+up,H(cx,cz)+1.3)+jy,cz);
    cam.fov=fov;cam.lookAt(k.x+Math.sin(turn)*on+jx,lift+AIM+jy,k.z+Math.cos(turn)*on);
    // 무대에서는 카메라가 카트 앞을 천천히 오간다. 화면이 좁으면 그만큼 물러선다.
    // 처음에는 뒷바퀴 곁에서 낮게 돌아 나와 앞에 선다.
    if(stage){spin+=dt;const q=calm?1:clamp(since/2),e=1-(1-q)**3,a=setups[stage].look+(calm?0:Math.sin(spin*.22)*.07*e)-(1-e)*1.5,need=Math.max(1,1.42/cam.aspect),near=Math.min(need,1.4),d=mix(4.9,S.d*near,e),y=k.y0+(1-e)*.35;yaw=a+Math.PI;fov=Math.atan(Math.tan(mix(46,S.fov,e)*Math.PI/360)*need/near)*360/Math.PI; /* 세로 화면에서는 더 물러서면 집 벽에 들어가므로 넓게 본다 */ cam.fov=fov;
      cam.position.set(k.x+Math.sin(a)*d,y+mix(.75,S.h,e)+(calm?0:Math.sin(spin*.31)*.06),k.z+Math.cos(a)*d);cam.lookAt(k.x,y+mix(.95,S.look,e),k.z);if(cam.aspect>1.2)cam.setViewOffset(w,h,-w*S.ox*e,-h*S.oy*e,w,h);else cam.clearViewOffset();}
    else if(cam.view)cam.clearViewOffset();
    if(film!==null)shoot(k,film);else if(wide!==1||cam.reach!==1){cam.reach=1;reach(1);}
    cam.updateProjectionMatrix();cam.updateMatrixWorld();
    const y=stage?setups[stage].floor:H(k.x,k.z)+.1;kart.pose(k,y,stage?0:pitchAt(k),dt,time);if(stage){act(dt);if(!calm){const j=Math.abs(Math.sin(time*5))*clamp((since-1)/.4);kart.body.position.y+=j*S.hop*.36;kart.body.rotation.z+=Math.sin(time*5)*.025*clamp((since-1)/.4);}}else mark(k);if(!stage)emit(k,dt);drift(dt);
    drop.visible=dark;drop.position.set(k.x,y+.03,k.z);drop.rotation.set(-Math.PI/2,0,k.a);drop.scale.setScalar(fit);
    // 그림자 상자를 카트 앞쪽에 맞추되, 한 점 단위로 옮겨 그림자가 떨리지 않게 한다. 세 장면에 한 번, 또는 상자에서 멀어졌을 때만 옮긴다.
    const grid=BOX*wide*2/2048*4;const far=stage?2:film!==null?mix(16,2,around(film)):16;C.set(k.x+Math.sin(yaw)*far,y,k.z+Math.cos(yaw)*far);if(film!==null)C.lerp(CF.set(mix(LK.x,cam.position.x,.35),y,mix(LK.z,cam.position.z,.35)),clamp((wide-1)*4));X.set(SUN.z,0,-SUN.x).normalize();Y.crossVectors(SUN,X);const a=C.dot(X),b=C.dot(Y);C.addScaledVector(X,Math.round(a/grid)*grid-a).addScaledVector(Y,Math.round(b/grid)*grid-b);
    if(stage||cam.whole||heavy||left||++beat%3===0||cam.shade.c.distanceTo(C)>BOX*wide*.12||Math.abs(cam.shade.b/BOX/wide-1)>.1)fresh=true;
    if(fresh){cam.shade.c.copy(C);cam.shade.u.copy(X);cam.shade.v.copy(Y);cam.shade.b=BOX*wide;sun.target.position.copy(C);sun.position.copy(C).addScaledVector(SUN,95*wide);}
    spot.target.position.set(k.x,y+.7,k.z);spot.position.copy(spot.target.position).addScaledVector(SUN,95);spot.updateMatrixWorld();spot.target.updateMatrixWorld();
    trail(k,big);ringAge+=dt*2.6;kart.body.updateWorldMatrix(true,false);const jet=X.set(0,.55,-2.05).applyMatrix4(kart.body.matrixWorld);
    burst.visible=ringAge<1&&!calm;if(burst.visible){const out=1-(1-ringAge)**2.2;burst.position.set(k.x-Math.sin(k.way)*out*2,H(k.x,k.z)+.16,k.z-Math.cos(k.way)*out*2);burst.rotation.x=0;burst.scale.setScalar(fit*(big?3.6+out*6.6:2.8+out*3.2));burst.material.opacity=Math.min(big?.9:.7,(1-ringAge)*1.5);}
    star.visible=boosting>0&&ringAge<.34&&!calm;if(star.visible){const t=ringAge/.34;star.position.copy(jet);star.quaternion.copy(cam.quaternion).multiply(FQ.setFromEuler(FE.set(0,0,.2+t*.5)));star.scale.setScalar(fit*(film!==null?1.5:big?3.2:2.2)*(.6+.55*Math.sin(Math.min(1,t*1.5)*Math.PI/2)));star.material.opacity=.95*(1-t**3);star.material.color.set(big?'#fff8c5':'#d9ffff');}
    shine.visible=kind>0;if(kind){shine.position.copy(jet);shine.quaternion.copy(cam.quaternion);shine.scale.setScalar(fit*(big?4.6:3.4)*(.95+Math.random()*.1));shine.material.color.set(big?'#ff8a2e':'#3f9cff');shine.material.opacity=.4;}
    // 내 카트와 겹칠 만큼 가까우면 유령을 숨긴다.
    if(ghostPose&&Math.hypot(ghostPose.x-k.x,ghostPose.z-k.z)<2.6)ghostPose=null;
    ghost.show(!!ghostPose);if(ghostPose){const g={steer:0,slip:0,offroad:false,boost:0,mini:0,start:0,...ghostPose};ghost.pose(g,H(g.x,g.z)+.1,pitchAt(g),dt,time);}
    cam.kart=film!==null?null:k;world.step(time,cam,stage?setups[stage].at.map(g=>g.who):null,fresh);
    pMat.uniforms.zoom.value=renderer.domElement.height/2/Math.tan(cam.fov*Math.PI/360);
    const fog=scene.fog,near=fog.near,far2=fog.far;clear.value=1+((cam.reach||1)-1)*1.6;fog.near*=clear.value;fog.far*=clear.value;
    if(!quiet)renderer.render(scene,cam);fog.near=near;fog.far=far2;
    if(left){wait();if(left--<5)laps.push(performance.now()-from);if(!left)choose(laps.sort((a,b)=>a-b)[1],told);}
  },
  info:()=>({calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,sharp,width:canvas.width,height:canvas.height,cost:spent,shadow:!dark})};
};
