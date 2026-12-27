// 길가에서 응원하는 손님들. 응원석, 돗자리, 온천물, 통나무, 짚단에 무리 지어 있다가 카트가 오면 바라보고 뛴다. 보이는 것만 정한다.
// 자리: m 출발선에서 잰 거리, side 왼쪽 +1 오른쪽 -1, off 난간에서 떨어진 거리, who [손님, 길을 따라, 길 쪽으로, 높이, 깃발(1 남색, 2 크림색)]
window.CROWD=[
  {m:-13.5,side:1,off:1.7,kind:'stand',who:[['danhong',-2.8,-.8,1,1],['acorn',0,-.8,1],['chamusae',2.7,-.8,1],['puru',-1.5,-2.5,1.95,2],['todok',1.5,-2.5,1.95,1]]},
  {m:-12.4,side:-1,off:1.7,kind:'stand',who:[['peach',-2.8,-.8,1,2],['bami',0,-.8,1,1],['lily',2.8,-.8,1],['solpangu',-1.4,-2.5,1.95],['mushroom',1.6,-2.5,1.95,2]]},
  {m:27,side:1,off:1.7,kind:'stand',who:[['duck',-2.8,-.8,1,1],['sunflower',0,-.8,1],['hamster',2.8,-.8,1,2],['bami',-1.5,-2.5,1.95],['puru',1.5,-2.5,1.95,1]]},
  {m:16.5,side:-1,off:1.7,kind:'row',who:[['chamusae',-2.6,-.8,1],['todok',0,-.8,1,2],['acorn',2.6,-.8,1,1]]},
  {m:31.5,side:-1,off:1.7,kind:'row',who:[['danhong',-2.5,-.8,1,2],['mushroom',0,-.8,1],['peach',2.7,-.8,1,1]]},
  {m:958.5,side:1,off:1.7,kind:'row',who:[['todok',-1.5,-.8,1,1],['bami',1.5,-.8,1]]},
  {m:958.5,side:-1,off:1.7,kind:'row',who:[['mushroom',-1.6,-.8,1,2],['danhong',1.5,-.8,1]]},
  {m:988.5,side:1,off:1.7,kind:'row',who:[['duck',-2.7,-.8,1,2],['lily',0,-.8,1],['hamster',2.6,-.8,1,1]]},
  {m:988.5,side:-1,off:1.7,kind:'row',who:[['sunflower',-2.6,-.8,1],['ginkgo',0,-.8,1,1],['puru',2.5,-.8,1,2]]},
  {m:162,side:1,off:1.75,kind:'deck',who:[['duck',-3,-.8,2.6,1],['danhong',-1,-.8,2.6],['acorn',1.1,-.8,2.6,2],['peach',3.1,-.8,2.6]]},
  {m:185,side:-1,off:2.2,kind:'picnic',who:[['ginkgo',-2.5,-1.5,.72],['chamusae',0,-2.7,.72,1],['lily',2.4,-1.4,.72]]},
  {m:215,side:1,off:1.75,kind:'deck',who:[['puru',-2.9,-.8,2.6,1],['hamster',-1,-.8,2.6],['todok',.9,-.8,2.6,2],['bami',2.9,-.8,2.6]]},
  {m:247,side:-1,off:2.2,kind:'picnic',who:[['mushroom',-2.4,-1.4,.72],['danhong',0,-2.7,.72,2],['acorn',2.4,-1.5,.72,1]]},
  {m:323,side:1,off:2.6,kind:'bath',who:[['jinuk',-2.9,-1.6,-.12],['peach',0,-3.2,.42],['miyo',2.9,-1.7,-.1]]},
  {m:358,side:-1,off:1.75,kind:'deck',who:[['todok',-2.9,-.8,2.6,2],['jinuk',-.7,-.8,2.6],['chamusae',1.5,-.8,2.6],['lily',3.2,-.8,2.6]]},
  {m:404,side:-1,off:2.6,kind:'bath',who:[['miyo',-2.8,-1.6,-.1],['duck',.2,-3.2,-.45],['hamster',2.9,-1.8,-.4]]},
  {m:456,side:1,off:1.75,kind:'deck',who:[['ginkgo',-2.6,-.8,2.6,1],['danhong',0,-.8,2.6,2],['chamusae',2.7,-.8,2.6]]},
  {m:518,side:1,off:1.75,kind:'deck',who:[['sunflower',-3,-.8,2.6],['solpangu',-1,-.8,2.6],['duck',1.1,-.8,2.6,1],['todok',3,-.8,2.6,2]]},
  {m:553,side:-1,off:2,kind:'log',who:[['puru',-2.5,-1,.62,1],['ginkgo',0,-1.1,.62,2],['bami',2.5,-1,.62]]},
  {m:646,side:-1,off:1.75,kind:'deck',who:[['mushroom',-2.8,-.8,2.6,2],['lily',-.6,-.8,2.6],['acorn',1.4,-.8,2.6,1],['solpangu',3.2,-.8,2.6]]},
  {m:726,side:1,off:1.75,kind:'deck',who:[['bami',-2.9,-.8,2.6,1],['todok',-1,-.8,2.6],['mushroom',1,-.8,2.6],['chamusae',3,-.8,2.6]]},
  {m:765,side:-1,off:2,kind:'log',who:[['puru',-2.5,-1,.62,1],['danhong',0,-1.1,.62],['acorn',2.6,-1,.62,2]]},
  {m:822,side:1,off:1.75,kind:'deck',who:[['sunflower',-2.9,-.8,2.6],['peach',-.8,-.8,2.6,1],['puru',1.2,-.8,2.6,2],['duck',3.1,-.8,2.6]]},
  {m:826,side:-1,off:2,kind:'hay',who:[['todok',-2.6,-1.2,.95,2],['hamster',0,-1.2,.95,1],['sunflower',2.6,-1.2,.95]]},
  {m:881,side:1,off:1.75,kind:'deck',who:[['hamster',-3,-.8,2.6,1],['danhong',-1,-.8,2.6],['ginkgo',1,-.8,2.6,2],['mushroom',3,-.8,2.6]]},
  {m:905,side:-1,off:2,kind:'hay',who:[['duck',-2.6,-1.2,.95,1],['lily',0,-1.2,.95],['bami',2.7,-1.2,.95,2]]},
];
window.createCrowd=function*(ctx){
'use strict';
const {scene,track,crowd,land,EDGE,beam,add,placed,calm,moving,shaded}=ctx;
const {T,TAU,mix,clamp,smooth,rnd,part,join,coarse,lathe,tube,rounded,surface,reseed}=window.KartShapes,{pointAt}=window.Race,SIZE=1.38;reseed(91);
const box=(w,h,d,at,color,r=.05,turn)=>part(rounded(w,h,d,r,1),{at,color,turn}),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
// ---- 자리 꾸미기. 가운데가 0, +z가 길 쪽 ----
const deck=(len,z0,z1,top,g)=>{for(let j=0,n=4;j<n;j++)g.push(box(len,.14,(z0-z1)/n-.05,[0,top-.07,z0-(j+.5)*(z0-z1)/n],['#d79a55','#cb8d4a'][j%2],.03));g.push(box(len+.1,.24,.12,[0,top-.24,z0-.02],'#8a4a2e',.03));for(const x of [-len/2+.2,0,len/2-.2])for(const z of [z0-.2,z1+.2])g.push(box(.24,top+1.2,.24,[x,top/2-.7,z],'#8a4a2e',.04));};
const pot=(x,y,z,g)=>{g.push(part(lathe([[0,0],[.22,.02],[.3,.18],[.24,.34],[.1,.4],[0,.42]],14),{at:[x,y,z],color:'#3a4a78'}),part(new T.SphereGeometry(.05,8,6),{at:[x,y+.45,z],color:'#ffc64a'}),part(tube([[x+.24,y+.16,z],[x+.4,y+.2,z],[x+.46,y+.36,z]],.05,6,6),{color:'#3a4a78'}));};
const plate=(x,y,z,g)=>{g.push(part(new T.CylinderGeometry(.36,.26,.08,16),{at:[x,y+.04,z],color:'#fff4dc'}));for(let i=0;i<4;i++)g.push(part(new T.SphereGeometry(.13,8,6),{at:[x+(i<3?Math.sin(i*2.1)*.16:0),y+(i<3?.17:.36),z+(i<3?Math.cos(i*2.1)*.16:0)],size:[1,.85,1],color:i%2?'#ffb7cf':'#fffaf0'}));};
// 기둥 사이에 건 작은 세모 깃발 줄
const bunting=(len,z,top,g)=>{const y=u=>top-.55*(1-(u*2-1)**2);for(const s of [-1,1])g.push(part(new T.CylinderGeometry(.07,.09,top+1.4,8),{at:[s*len/2,top/2-.7,z],color:'#8a4a2e'}),part(new T.SphereGeometry(.13,8,6),{at:[s*len/2,top+.05,z],color:'#ffc64a'}));
  g.push(part(tube(Array.from({length:9},(_,i)=>[(i/8-.5)*len,y(i/8),z]),.022,16,4),{color:'#fff4dc'}));const n=Math.round(len/.62);for(let i=0;i<n;i++){const u=(i+.5)/n;g.push(part(new T.ConeGeometry(.24,.5,3,1),{at:[(u-.5)*len,y(u)-.24,z],turn:[0,0,Math.PI],size:[1,1,.12],color:i%2?'#3a4a78':'#fff4dc'}));}};
const build={
  stand(g){deck(9,0,-1.65,.95,g);deck(9,-1.65,-3.4,1.9,g);bunting(9.2,-3.3,5.3,g);},
  deck(g){deck(8.6,0,-1.75,2.55,g);bunting(8.7,-1.6,7.1,g);}, // 화살표 판 뒤에서도 온몸이 보이는 높은 자리
  row(g,n){deck(n<3?6:8.4,0,-1.6,.95,g);},
  picnic(g){deck(7.4,-.1,-3.7,.6,g);const cloth=surface(20,10,(u,v)=>[(u-.5)*6.6,.63,-.35-v*3.1]);g.push(part(cloth,{color:'#fff4dc',paint:(c,x,y,z)=>{if(Math.floor((x+9)/.66)%2)c.set('#d9574c');if(Math.floor((z+9)/.62)%2)c.lerp(new T.Color('#fff4dc'),.45);}}));pot(-.6,.64,-1.2,g);plate(.55,.64,-1.1,g);plate(1.0,.64,-2.0,g);},
  bath(g){// 물에 뜬 나무 쟁반과 둥근 나무통
    g.push(part(new T.CylinderGeometry(.62,.55,.16,20),{at:[1.2,.1,-1.0],color:'#c98a4a'}));pot(1.05,.18,-1.0,g);plate(1.45,.18,-1.15,g);
    g.push(part(lathe([[0,-.3],[.78,-.3],[.86,.75],[.76,.75],[.7,.45],[0,.45]],22),{at:[-1.5,0,-3.7],color:'#c98a4a',paint:(c,x,y,z)=>c.multiplyScalar(.86+.16*Math.sin(Math.atan2(x+1.5,z+3.7)*14))}));for(const y of [.05,.55])g.push(part(new T.TorusGeometry(.84,.04,5,24),{at:[-1.5,y,-3.7],turn:[Math.PI/2,0,0],color:'#ffc64a'}));},
  log(g){for(const [x,l] of [[-2.05,3.9],[2.05,3.9]]){g.push(part(new T.CylinderGeometry(.52,.52,l,14),{at:[x,.24,-1],turn:[0,0,Math.PI/2],color:'#8a5638',paint:(c,X,y,z)=>c.multiplyScalar(.82+.2*Math.sin(Math.atan2(y-.24,z+1)*9)+.05*Math.sin(X*4))}));for(const s of [-1,1])g.push(part(new T.CylinderGeometry(.44,.44,.04,14),{at:[x+s*l/2,.24,-1],turn:[0,0,Math.PI/2],color:'#f0c88c'}));}},
  hay(g){for(const [x,z,r] of [[-2.6,-1.2,.1],[0,-1.2,-.08],[2.6,-1.2,.05]])for(let j=0;j<1;j++)g.push(part(rounded(2.35,1.1,1.6,.16,2),{at:[x,.4,z],turn:[0,r,0],color:'#ecc65c',paint:(c,X,y,Z)=>c.multiplyScalar(.86+.12*Math.sin(X*31+y*17)*Math.sin(y*23+Z*13)+.12*smooth(0,.95,y))}),part(rounded(.12,1.13,1.63,.03,1),{at:[x-.6,.4,z],turn:[0,r,0],color:'#b8543c'}),part(rounded(.12,1.13,1.63,.03,1),{at:[x+.6,.4,z],turn:[0,r,0],color:'#b8543c'}));},
};
const people=[],spots=[];
for(const s of window.CROWD){
  yield;
  const p=pointAt(track,(s.m+track.length)%track.length,s.side*(EDGE+s.off)),turn=p.a+(s.side>0?-Math.PI/2:Math.PI/2),c=Math.cos(turn),n=Math.sin(turn),to=(x,z)=>[p.x+x*c+z*n,p.z-x*n+z*c],soak=s.kind==='bath',road=soak||s.kind==='deck';
  let y=road?window.CROWD.level(s.m)+.03:-1e9;for(const x of [-3,0,3])for(const z of [0,-1.6,-3.2]){const q=to(x,z);if(!road)y=Math.max(y,land(...q));}
  const g=[];build[s.kind](g,s.who.length);const m=add(join(g.map(e=>placed(e,[p.x,y,p.z],turn))),beam,{cast:true});spots.push({m,x:p.x,z:p.z});
  s.who.forEach(([who,x,z,h,flag=0],i)=>{const q=to(x*(s.side>0?1:-1),z),k=people.length;people.push({who,x:q[0],y:y+h,z:q[1],base:turn,yaw:turn,e:0,ph:k*2.4,v:(k*7%5)*.22,flag,soak,size:SIZE*(s.kind==='deck'?1.12:1)*(who==='jinuk'||who==='miyo'?1.12:1)*(1+(k*5%4-1.5)*.03)});});
}
yield;
// ---- 손님 모형을 종류별로 묶어 그린다 ----
const names=[...new Set(people.map(q=>q.who))],AWAY=42,group={};for(const n of [...names])for(const away of [false,true]){yield;const m=new T.InstancedMesh(away?coarse(crowd.shape(n),.12):crowd.shape(n),crowd.skin,people.filter(q=>q.who===n).length);m.receiveShadow=true;m.frustumCulled=false;m.count=0;m.lit=m.all=0;m.onBeforeShadow=()=>{m.count=m.lit;};m.onBeforeRender=()=>{m.count=m.all;};scene.add(m);group[away?n+' 멀리':n]=m;}const herds=Object.values(group); // 42m보다 멀면 가벼운 모형으로 그린다
// 손에 쥔 깃발
const HOLD=[-.55,.58,.24]; // 손 자리가 없는 손님
yield .75;
yield* crowd.ready(scene,names);
yield .97;
const flags=[['#3a4a78','#fff4dc'],['#fff4dc','#3a4a78']].map(([a,b],i)=>{const g=[part(new T.CylinderGeometry(.028,.032,1.6,6),{at:[0,.55,0],color:'#8a4a2e'}),part(new T.SphereGeometry(.06,8,6),{at:[0,1.38,0],color:'#ffc64a'}),part(surface(6,3,(u,v)=>[-.03-u*.82,1.3-v*.56,.05*Math.sin(u*5)]),{color:a})];for(const s of [-1,1])g.push(part(new T.CircleGeometry(.16,14),{at:[-.42,1.02,.05*Math.sin(2.4)+s*.02],turn:[0,s>0?0:Math.PI,0],color:b}));
  const m=new T.InstancedMesh(join(g),new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide}),Math.max(1,people.filter(q=>q.flag===i+1).length));m.frustumCulled=false;m.count=0;scene.add(m);return m;});
const V=new T.Vector3(),Q=new T.Quaternion(),E=new T.Euler(0,0,0,'YXZ'),S=new T.Vector3(),M=new T.Matrix4(),F=new T.Matrix4();let last=0;
moving.push((t,cam,stage)=>{
  const dt=clamp(t-last,0,.1),far=130,eye=cam.position,to=cam.kart||eye;last=t;cam.updateMatrixWorld();const px=cam.projectionMatrix.elements[0],py=cam.projectionMatrix.elements[5];
  for(const s of spots)s.m.visible=Math.hypot(s.x-eye.x,s.z-eye.z)<(far+25)*(cam.reach||1);
  crowd.reset(cam.whole);for(const m of herds)m.count=0;for(const f of flags)f.count=0;const later=[];
  for(const q of people){
    const off=Math.hypot(q.x-eye.x,q.z-eye.z);if(off>far||stage?.includes?.(q.who))continue;
    const dx=to.x-q.x,dz=to.z-q.z,d=Math.hypot(dx,dz);let up=0,lean=0,fat=1,tall=1;
    if(!calm){ // 카트를 눈으로 쫓고, 가까워질수록 높이 뛴다
      q.e+=((stage?.8:1-smooth(12,58,d))-q.e)*Math.min(1,dt*4);q.yaw+=wrap(q.base+clamp(wrap(Math.atan2(dx,dz)-q.base),-1.15,1.15)*(1-smooth(60,95,d))-q.yaw)*Math.min(1,dt*6);q.ph+=dt*(q.soak?1.5+q.e*3:4.4+q.v+q.e*3.4);
      const w=Math.sin(q.ph),j=Math.abs(w);if(q.soak){up=w*.05+q.e*.16*j;lean=w*(.03+q.e*.06);}else{up=j*(.06+.46*q.e);lean=w*(.03+.07*q.e);tall=.95+j*(.03+.07*q.e);fat=1.03-j*.05;}}
    // 화면 밖에 있으면 그리지 않는다
    V.set(q.x,q.y+1.4,q.z).applyMatrix4(cam.matrixWorldInverse);if(V.z>2.8||Math.abs(V.x)*px>-V.z+2.8*Math.hypot(1,px)||Math.abs(V.y)*py>-V.z+2.8*Math.hypot(1,py))continue;
    const k=q.size,m=group[off>AWAY?q.who+' 멀리':q.who],pose=M.compose(V.set(q.x,q.y+up,q.z),Q.setFromEuler(E.set(0,q.yaw,lean)),S.set(k*fat,k*tall,k*fat));
    // 그림자 상자 안에 있는 손님을 앞자리에 모아, 그림자를 그릴 때는 그 손님들만 그린다
    const dim=!!(cam.shade&&shaded(cam.shade,{x:q.x,y:q.y+1.4,z:q.z,r:2.8})),actor=crowd.nearby(q,off,pose,t,calm,dim);if(!actor){if(dim)m.setMatrixAt(m.count++,pose);else later.push([m,pose.clone()]);}
    if(q.flag){const h=actor?.hold()||crowd.hold(q.who)||HOLD,f=flags[q.flag-1],s=h[0]>0?-1:1;F.compose(V.set(...h),Q.setFromEuler(E.set(.12,s<0?Math.PI:0,s*(.22+(calm?0:Math.sin(q.ph*1.0+1)*(.12+.5*q.e))))),S.setScalar(.92));f.setMatrixAt(f.count++,M.multiply(F));}
  }
  crowd.settle(cam.whole);for(const m of herds)m.lit=m.count;for(const [m,pose] of later)m.setMatrixAt(m.count++,pose);
  for(const m of herds){m.all=m.count;m.visible=m.all>0;m.castShadow=m.lit>0;m.instanceMatrix.needsUpdate=true;}for(const f of flags){f.visible=f.count>0;f.instanceMatrix.needsUpdate=true;}
});
};
