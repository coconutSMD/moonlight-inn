// 결과 화면의 축하 무대: 둥근 마루, 등불 줄, 새 기록일 때 펴지는 커다란 부채와 꽃가루 대포. 카트 자리가 0, +z가 카트 앞, +x가 왼쪽.
window.createParty=function(ctx){
'use strict';
const {env,az}=ctx,{T,TAU,mix,clamp,smooth,part,join,lathe,tube,rounded,surface,paint}=window.KartShapes,TOP=.5,R=4.7;
const std=new T.MeshStandardMaterial({vertexColors:true,roughness:.62,envMap:env,envMapIntensity:.45,side:T.DoubleSide}),glow=new T.MeshBasicMaterial({vertexColors:true,toneMapped:false});
const group=new T.Group(),mesh=(list,mat,to=group,cast=true)=>{const m=new T.Mesh(join(list),mat);m.castShadow=cast;m.receiveShadow=true;to.add(m);return m;};
const petal=(g,x,y,r)=>{for(let j=0;j<5;j++){const q=j/5*TAU-Math.PI/2;g.beginPath();g.arc(x+Math.cos(q)*r*.62,y+Math.sin(q)*r*.62,r*.46,0,TAU);g.fill();}};
// 둥근 마루: 밝은 나무에 남색 띠와 금테, 옆면은 세로 줄무늬
{
  const top=paint(1024,1024,g=>{g.fillStyle='#e9c48c';g.fillRect(0,0,1024,1024);for(let i=0;i<16;i++){g.fillStyle=['#efce9a','#e6bf85','#ebc88f'][i%3];g.fillRect(0,i*64,1024,62);g.fillStyle='#b98a52';g.fillRect(0,i*64+61,1024,3);}
    const ring=(r,w,c)=>{g.lineWidth=w;g.strokeStyle=c;g.beginPath();g.arc(512,512,r,0,TAU);g.stroke();};ring(446,92,'#3a4a78');ring(488,9,'#ffc83d');ring(402,9,'#ffc83d');g.fillStyle='#fff1d8';for(let i=0;i<20;i++){const q=i/20*TAU;petal(g,512+Math.cos(q)*446,512+Math.sin(q)*446,25);}g.fillStyle='#3a4a78';for(let i=0;i<20;i++){const q=i/20*TAU;g.beginPath();g.arc(512+Math.cos(q)*446,512+Math.sin(q)*446,6,0,TAU);g.fill();}});
  const disc=new T.Mesh(new T.CircleGeometry(R,64),new T.MeshStandardMaterial({map:top,roughness:.6,envMap:env,envMapIntensity:.4}));disc.rotation.x=-Math.PI/2;disc.position.y=TOP;disc.receiveShadow=true;group.add(disc);
  const side=[],n=48;for(let i=0;i<n;i++)side.push(part(new T.CylinderGeometry(R,R+.12,TOP-.1,2,1,true,i/n*TAU,TAU/n),{at:[0,(TOP-.1)/2,0],color:i%2?'#fff1d8':'#c9453c'}));side.push(part(new T.TorusGeometry(R,.07,8,64),{at:[0,TOP-.06,0],turn:[Math.PI/2,0,0],color:'#ffc83d'}),part(new T.TorusGeometry(R+.14,.08,6,64),{at:[0,.05,0],turn:[Math.PI/2,0,0],color:'#6e3d2c'}));mesh(side,std);
}
// 카메라가 보는 쪽으로 세우는 것들: back은 카트에서 카메라 반대쪽으로 떨어진 거리, x는 화면 오른쪽
const face=new T.Group();face.rotation.y=az;group.add(face);
{ // 등불 줄
  const pole=[],W=6.4,H=6.7,Z=-6.2,sag=u=>H-.5-1.15*(1-(u*2-1)**2);
  for(const s of [-1,1])pole.push(part(new T.CylinderGeometry(.11,.15,H,10),{at:[s*W,H/2,Z],color:'#c9453c'}),part(lathe([[0,0],[.42,0],[.42,.25],[.2,.45],[0,.45]],14),{at:[s*W,0,Z],color:'#cfc4b8'}),part(new T.SphereGeometry(.22,12,9),{at:[s*W,H+.12,Z],color:'#ffc83d'}),part(new T.CylinderGeometry(.17,.17,.16,12),{at:[s*W,H-.45,Z],color:'#ffc83d'}));
  pole.push(part(tube(Array.from({length:17},(_,i)=>[mix(-W,W,i/16),sag(i/16),Z]),.03,40,5),{color:'#4a2f2a'}));const lamps=[];
  for(let i=1;i<10;i++){const u=i/10,x=mix(-W,W,u),y=sag(u)-.55;lamps.push(part(new T.SphereGeometry(.36,16,12),{at:[x,y,Z],size:[1,.9,1],color:'#ffc873',paint:(c,X,Y)=>c.lerp(new T.Color('#ffab4a'),smooth(.05,.34,Math.abs(Y-y))).lerp(new T.Color('#fff0c4'),.5*smooth(.2,0,Math.abs(Y-y)))}));for(const s of [-1,1])pole.push(part(new T.CylinderGeometry(.17,.17,.09,12),{at:[x,y+s*.33,Z],color:'#8a3a26'}));pole.push(part(new T.CylinderGeometry(.012,.012,.3,4),{at:[x,y+.48,Z],color:'#4a2f2a'}),part(new T.ConeGeometry(.055,.3,6),{at:[x,y-.5,Z],turn:[Math.PI,0,0],color:'#c9453c'}));}
  mesh(pole,std,face);const l=new T.Mesh(join(lamps),glow);face.add(l);
}
// 커다란 접부채: 한쪽에서부터 차르르 펴진다
const fan=new T.Group(),FAN=4.9,ARC=2.62,SLICES=18,leaves=[];fan.position.set(-.15,TOP+.55,-4.3);face.add(fan);
{
  const paper=paint(1024,512,(g,w,h)=>{const s=g.createLinearGradient(0,0,0,h);s.addColorStop(0,'#3a4a78');s.addColorStop(.3,'#3a4a78');s.addColorStop(.301,'#ffc83d');s.addColorStop(.345,'#ffc83d');s.addColorStop(.346,'#fff4de');s.addColorStop(1,'#ffe9c2');g.fillStyle=s;g.fillRect(0,0,w,h);g.fillStyle='#ffc83d';g.fillRect(0,0,w,16);g.fillStyle='#fff1d8';for(let i=0;i<9;i++)petal(g,(i+.5)/9*w,88,38);g.fillStyle='#3a4a78';for(let i=0;i<9;i++){g.beginPath();g.arc((i+.5)/9*w,88,9,0,TAU);g.fill();}}),mat=new T.MeshLambertMaterial({map:paper,side:T.DoubleSide,emissive:'#ffffff',emissiveMap:paper,emissiveIntensity:.22}),wood=[];
  for(let i=0;i<SLICES;i++){ // 살 하나에 종이 한 폭. 두 쪽으로 접혀 주름이 진다
    const half=ARC/SLICES/2,g=surface(2,1,(u,v)=>{const a=(u-.5)*2.1*half,r=mix(FAN,FAN*.36,v);return [Math.sin(a)*r,Math.cos(a)*r,(u===.5?.16:0)*(1-v*.5)];}),uv=g.attributes.uv;for(let j=0;j<uv.count;j++)uv.setXY(j,(i+uv.getX(j))/SLICES,1-uv.getY(j));
    const leaf=new T.Group(),m=new T.Mesh(g,mat);leaf.add(m);const rib=new T.Mesh(join([part(rounded(.1,FAN*.985,.05,.02,1),{at:[0,FAN*.49,-.05],color:'#8a4a2e'})]),std);rib.rotation.z=half;leaf.add(rib);leaf.position.z=i*.004;fan.add(leaf);leaves.push(leaf);}
  wood.push(part(new T.CylinderGeometry(.3,.3,.3,20),{at:[0,0,0],turn:[Math.PI/2,0,0],color:'#ffc83d'}),part(new T.CylinderGeometry(.14,.14,.36,14),{at:[0,0,0],turn:[Math.PI/2,0,0],color:'#c9453c'}));mesh(wood,std,fan);
}
// 꽃가루 대포 한 쌍
const guns=[[-3.35,-2.9,-.3],[3.95,-2.0,.3]].map(([x,z,tilt])=>{const g=new T.Group();g.position.set(x,TOP,z);const barrel=new T.Group();barrel.rotation.set(.12,0,-tilt);g.add(barrel);mesh([part(lathe([[0,.1],[.2,.1],[.24,.3],[.3,1.15],[.36,1.2],[.36,1.3],[.27,1.3],[.2,.5],[0,.5]],20),{color:'#3a4a78',paint:(c,X,y)=>{if(y>1.16||Math.abs(y-.42)<.07)c.set('#ffc83d');}})],std,barrel);mesh([part(rounded(.8,.24,.62,.08,2),{at:[0,.12,0],color:'#8a4a2e'})],std,g);face.add(g);return {g,barrel,x,z,tilt};});
group.visible=false;
return {group,TOP,
  // t: 무대가 열린 뒤 흐른 시간
  step(t,best,calm){fan.visible=best;for(const q of guns)q.g.visible=best;if(!best)return;const u=calm?1:1-(1-clamp((t-.35)/.75))**3,over=calm?0:Math.sin(clamp((t-1.05)/.5)*Math.PI)*.012;leaves.forEach((l,i)=>l.rotation.z=(ARC/2-(i+.5)/SLICES*ARC)*(u+over)-(1-u)*1.15);for(const q of guns){const k=calm?0:Math.max(0,1-Math.abs(t-1.02)/.12);q.barrel.position.y=-.16*k;q.barrel.scale.set(1+.14*k,1-.16*k,1+.14*k);}},
  // 대포 끝의 자리와 쏘는 쪽(무대 기준)
  muzzles:guns.map(q=>{const c=Math.cos(az),s=Math.sin(az),x=q.x+Math.sin(q.tilt)*1.3,z=q.z,vx=Math.sin(q.tilt);return {p:[x*c+z*s,TOP+1.25,-x*s+z*c],d:[vx*c,1,-vx*s]};})};
};
