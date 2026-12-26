// 숲길 트랙의 풍경. 하늘, 땅, 등불, 여관, 출발 문, 온천, 응원하는 손님. 길은 model-track.js, 나무와 소품은 model-nature.js.
window.createWorld=function(scene,track,crowd,env,H,road,calm,air){
'use strict';
const K=window.KartShapes,{T,TAU,mix,clamp,smooth,rnd,part,join,loft,lathe,tube,rounded,surface,blob,paint}=K,{TUNE,pointAt}=window.Race;
const {nodes,count,step,length}=track,EDGE=TUNE.half+TUNE.verge,HALF=TUNE.half,V=new T.Vector3(),Q=new T.Quaternion(),E=new T.Euler(),S=new T.Vector3(),M=new T.Matrix4();
const lambert=(o={})=>new T.MeshLambertMaterial({vertexColors:true,...o}),std=(o={})=>new T.MeshStandardMaterial({vertexColors:true,roughness:.7,envMap:env,envMapIntensity:.45,...o});
const add=(geo,mat,{cast=false,get=true,to=scene}={})=>{const m=new T.Mesh(geo,mat);m.castShadow=cast;m.receiveShadow=get;to.add(m);return m;};
const zones=window.courseZones(track);
// 눈에 보이는 땅 높이. 온천 구간은 물이 고이게 땅을 낮추고, 물가는 물보다 높인다.
const land=(x,z,sink=0,q=zones.near(x,z))=>{const h=H(x,z,sink),s=zones.zoneOf(q.i);if(s.id!=='spring'||q.d>EDGE+40)return h;const d=((q.i-s.from)%count+count)%count,w=clamp(Math.min(d,s.span-d)/3),y=nodes[q.i].y,bowl=1-smooth(EDGE+14,EDGE+19,q.d),rim=smooth(EDGE+14,EDGE+20,q.d)*(1-smooth(EDGE+24,EDGE+40,q.d));return mix(h,mix(mix(h,Math.max(h,y+1.1),rim),y-1.5,bowl),w);};
const moving=[],at=(n,s,h=0)=>[n.x+Math.cos(n.a)*s,road(n)+h,n.z-Math.sin(n.a)*s];

// ---- 하늘, 구름, 먼 산 ----
const sky=new T.Group();scene.add(sky);
{
  const dome=new T.Mesh(new T.SphereGeometry(700,32,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,uniforms:{sun:{value:new T.Vector3(-60,58,-40).normalize()}},
    vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position.z=gl_Position.w*.99999;}',
    fragmentShader:'varying vec3 d;uniform vec3 sun;void main(){vec3 n=normalize(d);float h=max(0.,n.y);vec3 c=mix(vec3(.80,.945,1.),vec3(.33,.72,.985),smoothstep(0.,.32,h));c=mix(c,vec3(.10,.44,.90),smoothstep(.25,.95,h));float s=max(0.,dot(n,sun));c+=vec3(1.,.86,.55)*(pow(s,9.)*.22+pow(s,220.)*.7);gl_FragColor=vec4(c,1.);}'}));
  dome.renderOrder=-3;sky.add(dome);
  const cloud=salt=>paint(512,256,(g,w,h)=>{
    K.reseed(salt);const puffs=[];for(let i=0;i<26;i++){const u=rnd(-1,1);puffs.push([w/2+u*w*.36,h*.68-rnd(0,1)*(1-u*u)*h*.36,rnd(24,52)*(1-.45*Math.abs(u))]);}
    for(const [dx,dy,k,c] of [[0,7,1.04,'#a9cdeb'],[0,1,1,'#dcedfa'],[-5,-7,.86,'#ffffff']])for(const [x,y,r] of puffs){const s=g.createRadialGradient(x+dx,y+dy,r*k*.6,x+dx,y+dy,r*k);s.addColorStop(0,c);s.addColorStop(1,c+'00');g.fillStyle=s;g.beginPath();g.arc(x+dx,y+dy,r*k,0,TAU);g.fill();}
  });
  const kinds=[5,21,77].map(n=>new T.MeshBasicMaterial({map:cloud(n),transparent:true,depthWrite:false,fog:false,toneMapped:false}));K.reseed(40);
  for(let i=0;i<24;i++){const a=i/24*TAU+rnd(-.1,.1),e=i%3?rnd(.13,.24):rnd(.3,.6),w=rnd(170,330),m=new T.Mesh(new T.PlaneGeometry(w,w*.5),kinds[i%3]);m.position.set(Math.sin(a)*Math.cos(e)*600,Math.sin(e)*600,Math.cos(a)*Math.cos(e)*600);m.lookAt(0,0,0);m.renderOrder=-2;sky.add(m);}
  for(const [r,base,amp,f,lo,hi] of [[520,30,150,5,'#b5e0f2','#86b9e8'],[450,18,104,7,'#a3dbd2','#74b8cc'],[385,10,66,9,'#8fd092','#58a888']]){
    const a=new T.Color(lo),b=new T.Color(hi),g=surface(180,4,(u,v)=>{const t=u*TAU,h=base+amp*Math.abs(.55*Math.sin(t*f+r)+.3*Math.sin(t*(f*2+1)+1.3)+.2*Math.sin(t*(f*4+1)+r));return [-6+Math.sin(t)*(r-v*12),mix(-14,h,v),108+Math.cos(t)*(r-v*12)];}),c=[];
    const p=g.attributes.position;for(let i=0;i<p.count;i++){const k=clamp((p.getY(i)+8)/(base+amp*.8)),o=a.clone().lerp(b,k);c.push(o.r,o.g,o.b);}g.setAttribute('color',new T.Float32BufferAttribute(c,3));
    const m=new T.Mesh(g,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,fog:false}));m.renderOrder=-1;scene.add(m);}
}

// ---- 땅 ----
{
  const grass=paint(512,512,(g,w,h)=>{
    g.fillStyle='#f3f7e6';g.fillRect(0,0,w,h);K.reseed(3);
    for(let i=0;i<120;i++){const x=rnd(0,w),y=rnd(0,h),r=rnd(24,70),c=i%2?'255,255,240':'206,222,178';for(const dx of [-w,0,w])for(const dy of [-h,0,h]){if(x+dx<-r||x+dx>w+r||y+dy<-r||y+dy>h+r)continue;const s=g.createRadialGradient(x+dx,y+dy,0,x+dx,y+dy,r);s.addColorStop(0,'rgba('+c+',.3)');s.addColorStop(1,'rgba('+c+',0)');g.fillStyle=s;g.fillRect(x+dx-r,y+dy-r,r*2,r*2);}}
    g.lineCap='round';for(let i=0;i<950;i++){const x=rnd(8,w-8),y=rnd(14,h-4),l=rnd(5,12);g.strokeStyle=['#c9dba4','#ffffff','#dbe8bd','#b9d08f'][i%4];g.globalAlpha=.75;g.lineWidth=rnd(1.5,3);g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+rnd(-2,2),y-l*.6,x+rnd(-5,5),y-l);g.stroke();}g.globalAlpha=1;
  },{repeat:true});
  const g=new T.PlaneGeometry(900,900,170,170);g.rotateX(-Math.PI/2);g.translate(-6,0,108);
  const p=g.attributes.position,uv=g.attributes.uv,col=[],far=new T.Color('#5fae4a'),o=new T.Color(),u=new T.Color(),tone=(z,c,n,k)=>c.copy(z.C[0]).lerp(z.C[1],n*.8).lerp(z.C[2],k);
  for(let i=0;i<p.count;i++){const x=p.getX(i),z=p.getZ(i),q=zones.near(x,z),d=Math.hypot(x+6,z-108);p.setY(i,land(x,z,.14,q)-Math.max(0,d-370)*1.5);uv.setXY(i,x/13,z/13); // 땅은 먼 산 앞에서 끝난다. 하늘에서 볼 때 산이 땅을 뚫고 나오지 않는다
    const n=.5+.5*Math.sin(x*.05+Math.sin(z*.07)*1.7)*Math.cos(z*.043),k=.45*smooth(.2,1,Math.sin(x*.13+z*.09)),[A,B,t]=zones.blend(q.i,8);tone(A,o,n,k);if(t)o.lerp(tone(B,u,n,k),t);o.lerp(far,Math.max(smooth(180,320,d),smooth(45,110,q.d)*.75));col.push(o.r,o.g,o.b);}
  g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.computeVertexNormals();add(g,lambert({map:grass}));
}

// ---- 여러 번 쓰는 모형을 한 번에 그린다 ----
// 화면과 그림자 상자에 걸리는 것만 앞자리로 모은다. 그림자가 지는 것(lit)을 맨 앞에 두어 그림자를 그릴 때는 거기까지만 그린다.
const packs=[];
const WIDE=.88;let looked=new T.Vector3(),aimed=new T.Vector3(),aim=new T.Vector3();
function sight(cam){ // 카메라에 보이는 범위의 옆면 네 개와 앞면. 안쪽이 +. 몇 장면 동안 그대로 쓰므로 옆을 조금 넓게 잡는다
  const e=M.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse).elements;
  return [[0,1],[0,-1],[1,1],[1,-1],[2,1]].map(([r,s])=>{const p=[0,4,8,12].map(c=>e[c+3]+s*(r<2?WIDE:1)*e[c+r]),l=Math.hypot(p[0],p[1],p[2]);return p.map(v=>v/l);});
}
const seen=(P,s)=>{for(const p of P)if(p[0]*s.x+p[1]*s.y+p[2]*s.z+p[3]<-s.r)return false;return true;};
// 해 쪽에서 본 그림자 상자 안인지
const shaded=(o,s)=>{const x=s.x-o.c.x,y=s.y-o.c.y,z=s.z-o.c.z,b=o.b+s.r;return Math.abs(x*o.u.x+y*o.u.y+z*o.u.z)<b&&Math.abs(x*o.v.x+y*o.v.y+z*o.v.z)<b;};
const ball=l=>{const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(const s of l)[s.x,s.y,s.z].forEach((v,i)=>{lo[i]=Math.min(lo[i],v-s.r);hi[i]=Math.max(hi[i],v+s.r);});const [x,y,z]=lo.map((v,i)=>(v+hi[i])/2);return {x,y,z,r:Math.max(...l.map(s=>Math.hypot(s.x-x,s.y-y,s.z-z)+s.r))};};
// far: 이보다 멀면 그리지 않는다(작은 것들). cell(m) 칸을 통째로 켜고 끈다
function scatter(geo,mat,list,{cast=false,cell=120,get=false,far=0}={}){
  if(!list.length)return;geo.computeBoundingSphere();
  const m=new T.InstancedMesh(geo,mat,list.length),B=geo.boundingSphere,c=new T.Color(),cells=new Map(),into=(map,k,v)=>map.has(k)?map.get(k).push(v):map.set(k,[v]);
  list.forEach((o,i)=>{const s=o.s||1;M.compose(V.set(o.x,o.y,o.z),Q.setFromEuler(E.set(o.t||0,o.r||0,o.q||0,'YXZ')),Array.isArray(s)?S.set(...s):S.setScalar(s));m.setMatrixAt(i,M);if(o.c)m.setColorAt(i,c.set(o.c));V.copy(B.center).applyMatrix4(M);into(cells,Math.floor(o.x/cell)+','+Math.floor(o.z/cell),{i,x:V.x,y:V.y,z:V.z,r:B.radius*M.getMaxScaleOnAxis()+.5});});
  // 칸 안에서 다시 나눈다. 큰 것은 하나씩, 풀처럼 작은 것은 30m씩 함께 켠다
  const size=(geo.index?geo.index.count:geo.attributes.position.count)/3,sets=[...cells.values()].map(l=>{const near=new Map();for(const s of l)into(near,size>250?s.i:Math.floor(s.x/30)+','+Math.floor(s.z/30),s);return {...ball(l),sets:[...near.values()].map(q=>({...ball(q),at:q.map(s=>s.i)}))};});
  const from=m.instanceMatrix.array.slice(),hue=m.instanceColor?.array.slice();let was=[];
  m.receiveShadow=get;m.frustumCulled=false;let all=0,lit=0;m.onBeforeShadow=()=>{m.count=lit;};m.onBeforeRender=()=>{m.count=all;};scene.add(m);
  packs.push((P,cam)=>{
    const front=[],back=[];
    for(const g of sets){if(far&&P&&Math.hypot(g.x-cam.position.x,g.z-cam.position.z)-g.r>=far*(cam.reach||1))continue;
      const see=!P||seen(P,g),dim=cast&&(!P||cam.shade&&shaded(cam.shade,g));if(!see&&!dim)continue;
      for(const s of g.sets)if(dim&&(!P||shaded(cam.shade,s)))front.push(s);else if(see&&(!P||seen(P,s)))back.push(s);}
    const now=front.concat(back);lit=front.reduce((n,s)=>n+s.at.length,0);
    if(now.length!==was.length||now.some((s,i)=>s!==was[i])){was=now;all=0;
      for(const s of now)for(const i of s.at){m.instanceMatrix.array.set(from.subarray(i*16,i*16+16),all*16);if(hue)m.instanceColor.array.set(hue.subarray(i*3,i*3+3),all*3);all++;}
      for(const [q,n] of [[m.instanceMatrix,16],[m.instanceColor,3]])if(q&&all){q.clearUpdateRanges();q.addUpdateRange(0,all*n);q.needsUpdate=true;}}
    m.count=all;m.visible=all>0;m.castShadow=lit>0;
  });
}
// 코스 전체에 걸친 큰 면을 칸으로 잘라, 보이는 칸만 그린다. 꼭짓점은 함께 쓴다
function carve(m,cell){
  const g=m.geometry,p=g.attributes.position,ix=g.index?.array||Uint32Array.from({length:p.count},(_,i)=>i),cells=new Map(),mid=(i,k)=>Math.floor((p.getComponent(ix[i],k)+p.getComponent(ix[i+1],k)+p.getComponent(ix[i+2],k))/3/cell);
  for(let i=0;i<ix.length;i+=3){const k=mid(i,0)+','+mid(i,2);let l=cells.get(k);if(!l)cells.set(k,l=[]);l.push(ix[i],ix[i+1],ix[i+2]);}
  for(const l of cells.values()){const q=new T.BufferGeometry(),part=new T.Mesh(q,m.material),lo=new T.Vector3(1e9,1e9,1e9),hi=new T.Vector3(-1e9,-1e9,-1e9);for(const n in g.attributes)q.setAttribute(n,g.attributes[n]);
    q.setIndex(l);for(const i of l){V.fromBufferAttribute(p,i);lo.min(V);hi.max(V);}
    const c=lo.clone().add(hi).multiplyScalar(.5);let r=0;for(const i of l)r=Math.max(r,V.fromBufferAttribute(p,i).distanceTo(c));q.boundingSphere=new T.Sphere(c,r);part.castShadow=m.castShadow;part.receiveShadow=m.receiveShadow;scene.add(part);}
  m.removeFromParent();
}
// 길과 길가: 구간마다 다른 바닥, 난간, 절벽은 model-track.js에 있다
const course=window.createCourse({scene,track,zones,H,env,add,lambert,std,scatter,at,moving,calm});

// ---- 등롱, 줄등 ----
const lamp=[],lampFrame=[],glows=[];
const lantern=(r,color)=>part(lathe([[0,-r*.95],[r*.45,-r*.92],[r*.86,-r*.6],[r,0],[r*.86,r*.6],[r*.45,r*.92],[0,r*.95]],20),{color,paint:(c,x,y,z,nx,ny)=>{c.lerp(new T.Color('#fff2b0'),.75*(1-Math.min(1,Math.abs(y)/r)));}}),cap=(r)=>[r*.98,-r*.98].map(y=>part(new T.CylinderGeometry(r*.42,r*.42,r*.18,14),{at:[0,y,0],color:'#3a2430'}));
const placed=(g,p,turn=0)=>{const q=g.clone();q.rotateY(turn);q.translate(...p);return q;};
{
  const L=lantern(.42,'#ffab4a'),C=join([...cap(.42),part(new T.CylinderGeometry(.03,.03,.5,5),{at:[0,-.66,0],color:'#ffc64a'})]);
  const pole=join([part(tube([[0,0,0],[0,2.6,0],[0,3.8,0],[.35,4.35,0],[1.0,4.5,0],[1.55,4.35,0]],.09,26,9),{color:'#7a3d2a'}),part(lathe([[0,0],[.42,0],[.42,.18],[.28,.3],[.2,.62],[0,.62]],16),{color:'#c9c2b8'}),part(new T.SphereGeometry(.13,12,8),{at:[1.55,4.35,0],color:'#ffc64a'})]);
  for(let i=8;i<count;i+=26)for(const s of [-1,1]){if(zones.zoneOf(i).id==='spring')continue;const n=nodes[i],p=at(n,s*(EDGE+1.1)),turn=n.a+(s>0?Math.PI:0);lampFrame.push(placed(pole,p,turn));const q=at(n,s*(EDGE+1.1-1.55),3.7);lamp.push(placed(L,q));lampFrame.push(placed(C,q));glows.push(q);}
  // 길을 가로지르는 줄등
  const S1=lantern(.34,'#ffab4a'),S2=S1,C2=join(cap(.34));
  for(const i of [16,34,50,482,498].map(x=>x%count)){const n=nodes[i],w=EDGE+1.2,sag=u=>7.6-1.7*(1-u*u),line=[];
    for(let j=-10;j<=10;j++)line.push(at(n,j/10*w,sag(j/10)));lampFrame.push(part(tube(line,.03,50,5),{color:'#4a2f2a'}));
    for(const s of [-1,1])lampFrame.push(part(tube([at(n,s*w,0),at(n,s*w,4),at(n,s*(w+.1),7.75)],.16,10,10),{color:'#b0502f'}),part(new T.SphereGeometry(.26,12,8),{at:at(n,s*(w+.1),7.9),color:'#ffc64a'}));
    for(let j=-4;j<=4;j++){const p=at(n,j/4.6*w,sag(j/4.6)-.45);lamp.push(placed(j%2?S2:S1,p));lampFrame.push(placed(C2,p));}}
}
// 하늘에 뜬 풍등
{
  const body=join([part(lathe([[.7,-1.1],[.95,-.5],[1.0,.2],[.75,.8],[0,1.1]],16),{color:'#ff9a4a',paint:(c,x,y)=>c.lerp(new T.Color('#fff0a8'),clamp(.75-(y+1.1)*.36))}),part(new T.TorusGeometry(.7,.06,6,20),{at:[0,-1.1,0],turn:[Math.PI/2,0,0],color:'#a8502a'})]),mat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide});K.reseed(31);
  for(let i=0;i<14;i++){const m=new T.Mesh(body,mat);const y=rnd(26,60);m.position.set(rnd(-170,160),y,rnd(-30,230));m.scale.setScalar(rnd(1.5,2.9));scene.add(m);moving.push(t=>{m.position.y=y+Math.sin(t*.35+i)*2.2;m.rotation.y=t*.12+i;});}
}

// ---- 기와지붕과 건물 ----
const tiles=paint(256,256,(g)=>{g.fillStyle='#7d3f2b';g.fillRect(0,0,256,256);for(let r=0;r<4;r++)for(let i=-1;i<5;i++){const x=i*64+(r%2)*32,y=r*64,s=g.createLinearGradient(0,y,0,y+64);const k=(i*7+r*5+20)%4;s.addColorStop(0,['#b9603f','#c86d48','#ad5638','#d07a50'][k]);s.addColorStop(1,['#e08a5c','#ee9a68','#d67e54','#f2a673'][k]);g.fillStyle='#6a3121';g.fillRect(x,y,64,64);g.fillStyle=s;g.beginPath();g.roundRect(x+2,y-10,60,68,18);g.fill();}},{repeat:true});
const slate=paint(128,64,(g)=>{const s=g.createLinearGradient(0,0,128,0);for(const [t,c] of [[0,'#1f2a45'],[.16,'#5d7098'],[.34,'#2b3757'],[.5,'#25304d'],[.8,'#3b4970'],[1,'#1f2a45']])s.addColorStop(t,c);g.fillStyle=s;g.fillRect(0,0,128,64);g.fillStyle='rgba(12,16,32,.4)';g.fillRect(0,58,128,6);},{repeat:true});
// 네 방향으로 흐르는 지붕. 모서리가 살짝 들린다.
function roof(w,d,h,ridge,lift,rep){
  const side=(W,D,turn,top)=>{const g=surface(28,10,(u,v)=>{const s=u*2-1,half=mix(top,W/2,v),x=s*half,y=h*(1-v)**1.35+lift*(Math.abs(s)**4)*v*v,z=mix(0,D/2,v);return [x,y,z];});g.rotateY(turn);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,(uv.getX(i)-.5)*W/rep,-uv.getY(i)*Math.hypot(D/2,h)/rep);return g;};
  const a=[side(w,d,0,ridge/2),side(w,d,Math.PI,ridge/2)],hip=(turn)=>{const g=surface(20,10,(u,v)=>{const s=u*2-1,z=s*d/2*v,x=mix(ridge/2,w/2,v),y=h*(1-v)**1.35+lift*(Math.abs(s)**4)*v*v;return [z*-1,y,x];});g.rotateY(turn);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,(uv.getX(i)-.5)*d/rep,-uv.getY(i)*Math.hypot(w/2,h)/rep);return g;};
  return [...a,hip(Math.PI/2),hip(-Math.PI/2)];
}
const roofMats={brown:new T.MeshLambertMaterial({map:tiles,side:T.DoubleSide}),slate:new T.MeshStandardMaterial({map:slate,side:T.DoubleSide,roughness:.45,envMap:env,envMapIntensity:.6})},beam=std({roughness:.65});
{// 여관: 있는 여관 그림을 보고 만든 두 층 건물
  const g=new T.Group(),y=Math.min(H(34,-34),H(12,-34),H(56,-34));g.position.set(33,y-.3,-37);g.rotation.y=.06;scene.add(g);const b=[],lit=[],box=(w,h,d,p,c,r=.12)=>b.push(part(rounded(w,h,d,r,2),{at:p,color:c}));
  box(43,1.5,17,[0,.75,0],'#b7aaa0',.3);for(let i=0;i<22;i++)box(1.86,.9,.5,[-20.6+i*1.96,.55,8.55],['#c9bdb2','#a89b92','#b9ada4'][i%3],.16);
  box(40,8.2,14,[0,5.4,0],'#a8683c');for(let i=0;i<9;i++)box(40.1,.12,14.12,[0,2.1+i*.9,0],'#8a5230',.04);
  for(const x of [-20,-12.5,-5,5,12.5,20])box(1.15,8.6,1.15,[x,5.5,7.4],'#7a452a',.18);box(42,.9,1,[0,9.3,7.5],'#7a452a',.16);
  for(const x of [-16.2,-8.7,8.7,16.2]){box(5.2,4.1,.5,[x,5.4,7.2],'#d99a4a',.14);lit.push(part(rounded(4.4,3.3,.3,.08,1),{at:[x,5.4,7.4],color:'#ffe08a',paint:(c,X,Y)=>c.lerp(new T.Color('#fffbe0'),clamp(.8-Math.abs(Y-5.4)*.4))}));for(let k=-2;k<3;k++)box(.1,3.4,.12,[x+k*.86,5.4,7.6],'#a8652f',.03);for(let k=-1;k<2;k++)box(4.4,.1,.12,[x,5.4+k*.95,7.6],'#a8652f',.03);}
  box(7.4,7.4,.9,[0,5.1,7.3],'#c5b9ae',.25);box(5.2,6.2,.7,[0,4.6,7.7],'#8f5226',.12);for(let k=-2;k<3;k++)box(.95,5.9,.12,[k*1.0,4.6,8.05],k%2?'#b06c36':'#a3622f',.05);b.push(part(new T.SphereGeometry(.22,12,8),{at:[1.8,4.6,8.2],color:'#ffc64a'}));
  box(15,5.4,9,[0,14.6,0],'#a8683c');for(const x of [-7.3,-2.5,2.5,7.3])box(.8,5.6,.8,[x,14.6,4.5],'#7a452a',.14);
  for(const x of [-4.9,0,4.9]){box(3.6,3,.4,[x,14.7,4.5],'#d99a4a',.1);lit.push(part(rounded(3,2.4,.3,.08,1),{at:[x,14.7,4.65],color:'#ffe08a'}));for(let k=-1;k<2;k++)box(.1,2.5,.1,[x+k*.8,14.7,4.85],'#a8652f',.03);}
  for(const x of [-3.9,3.9]){const p=[x,6.6,9.1];lit.push(placed(lantern(.75,'#ffab4a'),p));for(const c of cap(.75))b.push(placed(c,p));}
  box(12,2.2,.5,[0,11.0,8.4],'#5a2f20',.2);
  add(join(b),beam,{cast:true,to:g});add(join(lit),new T.MeshBasicMaterial({vertexColors:true}),{to:g,get:false});
  for(const [q,yy] of [[roof(50,24,5.4,17,1.5,3.2),9.4],[roof(21,15,5,7,1.2,3.2),17.1]])for(const r of q)add(r,roofMats.brown,{cast:true,to:g}).position.y=yy;
  const ridge=[part(tube([[-3.7,22.3,0],[0,22.15,0],[3.7,22.3,0]],.42,12,10),{color:'#8a4a30'})];for(const s of [-1,1])ridge.push(part(new T.SphereGeometry(.62,14,10),{at:[s*3.8,22.4,0],color:'#ffc64a'}));add(join(ridge),beam,{cast:true,to:g});
  const board=paint(512,96,(q)=>{q.fillStyle='#5a2f20';q.fillRect(0,0,512,96);q.font='68px Jua,sans-serif';q.textAlign='center';q.textBaseline='middle';q.fillStyle='#ffe9b8';q.fillText('모 량 여 관',256,52);});
  const m=add(new T.PlaneGeometry(10.6,1.95),new T.MeshLambertMaterial({map:board}),{to:g});m.position.set(0,11,8.68);
}
{// 출발 문: 붉은 기둥과 기와지붕
  const n=nodes[0],g=new T.Group();g.position.set(...at(n,0));g.rotation.y=n.a+Math.PI;scene.add(g);const w=EDGE+1.6,b=[],box=(W,h,d,p,c,r=.12)=>b.push(part(rounded(W,h,d,r,2),{at:p,color:c}));
  for(const s of [-1,1]){b.push(part(new T.CylinderGeometry(.72,.78,8.4,24),{at:[s*w,4.2,0],color:'#d32f34',paint:(c,x,y)=>c.multiplyScalar(mix(.75,1.05,clamp(y/4)))}));b.push(part(lathe([[0,0],[1.35,0],[1.35,.5],[1.05,.8],[.95,1.2],[0,1.2]],24),{at:[s*w,0,0],color:'#d5cdc4'}));b.push(part(new T.CylinderGeometry(.82,.82,.35,24),{at:[s*w,7.4,0],color:'#ffc64a'}));box(2.6,.6,1.5,[s*w,8.5,0],'#3f4f80',.14);}
  box(w*2+3.2,.8,1.0,[0,8.9,0],'#3f4f80',.16);box(w*2+4.4,.6,2.2,[0,9.7,0],'#d32f34',.14);for(let i=-11;i<=11;i++)box(.42,.42,3.6,[i*1.42,10.15,0],i%2?'#fff1d8':'#3f4f80',.08);
  add(join(b),beam,{cast:true,to:g});for(const r of roof(w*2+8,6.4,2.5,w*2+1.5,1.1,.9))add(r,roofMats.slate,{cast:true,to:g}).position.y=10.2;
  const L=lantern(.62,'#ffab4a');for(const s of [-1,1])for(const k of [.62,.86]){const p=[s*w*k,7.6-(k<.7?.35:0),.1];lampFrame.push(...cap(.62).map(c=>placed(placed(c,p),at(n,0),n.a+Math.PI)));lamp.push(placed(placed(L,p),at(n,0),n.a+Math.PI));}
  add(join([part(tube([[-w-.9,12.75,0],[0,12.6,0],[w+.9,12.75,0]],.28,20,10),{color:'#27324f'}),...[-1,1].map(s=>part(new T.SphereGeometry(.42,14,10),{at:[s*(w+1),12.85,0],color:'#ffc64a'}))]),beam,{cast:true,to:g});
  const sign=paint(1024,232,(q)=>{q.fillStyle='#4a1f1a';q.beginPath();q.roundRect(0,0,1024,232,40);q.fill();q.lineWidth=16;q.strokeStyle='#ffc64a';q.beginPath();q.roundRect(14,14,996,204,30);q.stroke();q.font='128px Jua,sans-serif';q.textAlign='center';q.textBaseline='middle';q.lineJoin='round';q.lineWidth=20;q.strokeStyle='#1c0b0a';q.strokeText('모량여관 숲길',512,126);q.fillStyle='#fff4dc';q.fillText('모량여관 숲길',512,126);});
  for(const back of [0,1]){const m=add(new T.PlaneGeometry(10.4,2.35),new T.MeshBasicMaterial({map:sign,transparent:true}),{to:g});m.position.set(0,7.25,back?-.56:.56);m.rotation.y=back?Math.PI:0;}
  const check=paint(256,64,(q)=>{for(let x=0;x<16;x++)for(let y=0;y<4;y++){q.fillStyle=(x+y)%2?'#2b2230':'#fffaf0';q.fillRect(x*16,y*16,16,16);}});
  const line=add(new T.PlaneGeometry(HALF*1.86,3.4),new T.MeshLambertMaterial({map:check}),{to:g});line.rotation.x=-Math.PI/2;line.position.y=.125;
}
{// 온천
  const g=new T.Group();g.position.set(96,H(96,54)-.1,54);scene.add(g);K.reseed(14);const stones=[],w=add(new T.CircleGeometry(10,56),new T.MeshStandardMaterial({color:'#3fd0d2',roughness:.08,envMap:env,envMapIntensity:1.1}),{to:g});w.rotation.x=-Math.PI/2;w.position.y=.75;w.scale.set(1.15,.85,1);
  for(let i=0;i<34;i++){const a=i/34*TAU,k=rnd(1.1,1.75);stones.push(part(blob(2,.13,i),{at:[Math.cos(a)*12,.45,Math.sin(a)*9],size:[k*1.15,k*.85,k],turn:[0,a,0],color:['#b7afa8','#9f9793','#c9c1b8'][i%3],paint:(c,x,y,z,nx,ny)=>{c.multiplyScalar(mix(.6,1.1,ny*.5+.5));if(ny>.8&&i%2)c.lerp(new T.Color('#86c24a'),.7);}}));}
  for(const [x,y,z,k] of [[-11,1.6,-6,2.8],[-13,2.4,-3,2.6],[-9,3.2,-8,2.3],[-12,4.2,-5.6,2]])stones.push(part(blob(3,.13,x),{at:[x,y,z],size:k,color:'#a8a09a',paint:(c,X,Y,Z,nx,ny)=>{c.multiplyScalar(mix(.6,1.1,ny*.5+.5));if(ny>.7)c.lerp(new T.Color('#86c24a'),.7);}}));
  add(join(stones),std({roughness:.9}),{cast:true,to:g});
  const mist=paint(128,128,(q)=>{const s=q.createRadialGradient(64,64,4,64,64,62);s.addColorStop(0,'rgba(255,255,255,.75)');s.addColorStop(1,'rgba(255,255,255,0)');q.fillStyle=s;q.fillRect(0,0,128,128);});
  for(let i=0;i<9;i++){const m=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:mist,transparent:true,depthWrite:false}));g.add(m);const x=rnd(-8,8),z=rnd(-5,5);moving.push((t,cam)=>{const u=(t*.12+i/9)%1;m.position.set(x+Math.sin(t*.4+i)*1.2,1+u*9,z);m.scale.setScalar(4+u*7);m.material.opacity=.55*Math.sin(u*Math.PI);m.quaternion.copy(cam.quaternion);});}
}
const seats=window.CROWD.map(s=>pointAt(track,(s.m+length)%length,s.side*(EDGE+s.off+1.8))); // 응원하는 자리에는 나무와 바위를 두지 않는다
window.decorateCourse({scene,track,zones,course,land,env,add,lambert,std,scatter,at,moving,calm,crowd,roof,roofMats,lantern,cap,placed,avoid:(x,z)=>x>4&&x<66&&z<-14&&z>-62||Math.hypot(x-96,z-54)<21||seats.some(q=>Math.hypot(x-q.x,z-q.z)<5.6),seats});
add(join(lampFrame),beam,{cast:true});add(join(lamp),new T.MeshBasicMaterial({vertexColors:true}),{get:false});
{// 등불 둘레의 은은한 빛
  const halo=paint(128,128,(q)=>{const s=q.createRadialGradient(64,64,2,64,64,62);s.addColorStop(0,'rgba(255,214,120,.8)');s.addColorStop(.4,'rgba(255,170,80,.28)');s.addColorStop(1,'rgba(255,150,60,0)');q.fillStyle=s;q.fillRect(0,0,128,128);});
  const mat=new T.MeshBasicMaterial({map:halo,transparent:true,depthWrite:false,blending:T.AdditiveBlending,fog:false,opacity:.55}),mesh=new T.InstancedMesh(new T.PlaneGeometry(2.6,2.6),mat,glows.length);mesh.frustumCulled=false;scene.add(mesh);
  moving.push((t,cam)=>{glows.forEach((p,i)=>mesh.setMatrixAt(i,M.compose(V.set(...p),cam.quaternion,S.setScalar(1))));mesh.instanceMatrix.needsUpdate=true;});
}
// ---- 응원하는 손님: model-crowd.js ----
window.CROWD.level=m=>road(nodes[Math.round(((m+length)%length)/step)%count]);
window.createCrowd({scene,track,crowd,land,EDGE,beam,add,placed,calm,moving,shaded});
for(const m of [...scene.children])if(m.isMesh&&!m.isInstancedMesh&&!m.renderOrder&&!m.material.transparent&&m.position.lengthSq()===0&&(m.geometry.index?.count||0)>4500){m.geometry.computeBoundingSphere();const r=m.geometry.boundingSphere.radius;if(r>38)carve(m,r>400||!m.castShadow?100:44);}
// 구간마다 공기 색과 안개가 천천히 바뀐다
const tint=ZN=>({fog:new T.Color(ZN.fog),air:new T.Color(ZN.air),bounce:new T.Color(ZN.bounce),haze:ZN.haze}),moods=new Map(zones.ZONES.map(z=>[z,tint(z)]));let last=-1;
function mood(i,snap){const [a,b,t]=zones.blend(i,8),A=moods.get(a),B=moods.get(b),k=snap?1:.06,f=scene.fog;for(const [to,key] of [[f.color,'fog'],[air.color,'air'],[air.groundColor,'bounce']])to.lerp(tmp.copy(A[key]).lerp(B[key],t),k);f.near+=(mix(A.haze[0],B.haze[0],t)-f.near)*k;f.far+=(mix(A.haze[1],B.haze[1],t)-f.far)*k;}
const tmp=new T.Color();
return {sky,zoneAt:(x,z)=>zones.zoneOf(zones.near(x,z).i),step(t,cam,stage,fresh=true){const i=zones.near(cam.position.x,cam.position.z).i;mood(i,last<0||Math.abs(i-last)>12&&Math.abs(i-last)<count-12);last=i;sky.position.set(cam.position.x,0,cam.position.z);for(const f of moving)f(t,cam,stage,i);
  // 무엇을 그릴지는 그림자를 새로 만들 때나 카메라가 꽤 움직였을 때만 다시 고른다
  cam.getWorldDirection(aim);if(fresh||cam.whole||looked.distanceToSquared(cam.position)>20||aimed.dot(aim)<.9985){looked.copy(cam.position);aimed.copy(aim);const P=cam.whole?null:sight(cam);for(const f of packs)f(P,cam);}}}; // stage: 무대에 선 손님이 길가에 한 번 더 보이지 않게
};
