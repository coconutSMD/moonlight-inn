// 출발 신호등. 출발 문에서 줄을 타고 내려와 붉은 등이 하나씩 켜지고, 모두 초록으로 바뀌면 다시 올라간다.
window.createSignal=function(scene,env,crowd,spot,calm){
'use strict';
const {T,TAU,mix,clamp,part,join,lathe,tube,rounded,surface,paint}=window.KartShapes;
const root=new T.Group();root.position.set(spot.x,spot.y,spot.z);root.rotation.y=spot.a+Math.PI;root.scale.setScalar(spot.size);root.visible=false;scene.add(root);
const box=new T.Group();root.add(box);
const paintMat=new T.MeshStandardMaterial({vertexColors:true,roughness:.38,envMap:env,envMapIntensity:.7});
const add=(geo,mat,cast=false)=>{const m=new T.Mesh(geo,mat);m.castShadow=cast;box.add(m);return m;};
const GOLD='#ffc64a',RED='#dc3034',TEAL='#3f4f80',DARK='#1c0d20';
{
  const b=[part(rounded(6.3,2.3,1,.42,5),{color:RED,paint:(c,x,y)=>c.multiplyScalar(mix(.72,1.08,clamp(y/2.3+.5)))}),
    part(rounded(5.86,1.9,.3,.3,5),{at:[0,0,.42],color:GOLD}),part(rounded(5.6,1.64,.3,.22,5),{at:[0,0,.47],color:DARK}),
    // 위아래 청록 보와 들린 처마 끝
    part(tube([[-3.75,1.72,0],[-3,1.4,0],[-1.6,1.25,0],[0,1.2,0],[1.6,1.25,0],[3,1.4,0],[3.75,1.72,0]],.27,48,14),{color:TEAL}),
    part(tube([[-3.1,-1.16,.1],[0,-1.2,.1],[3.1,-1.16,.1]],.15,20,12),{color:TEAL})];
  for(const s of [-1,1]){
    b.push(part(new T.SphereGeometry(.34,20,14),{at:[s*3.78,1.74,0],color:GOLD}),part(new T.SphereGeometry(.2,16,12),{at:[s*3.12,-1.16,.1],color:GOLD}));
    b.push(part(tube([[s*2.3,1.2,0],[s*2.3,5,0],[s*2.3,9.5,0]],.055,4,8),{color:'#f1d9a4'}),part(new T.TorusGeometry(.17,.06,10,20),{at:[s*2.3,1.55,0],color:GOLD}));
    b.push(part(tube([[s*3.6,1.5,.05],[s*3.6,.95,.05]],.035,4,6),{color:DARK}));
    for(const y of [-.86,.86])b.push(part(new T.CylinderGeometry(.12,.14,.14,16),{at:[s*2.98,y,.52],turn:[Math.PI/2,0,0],color:GOLD}));
  }
  add(join(b),paintMat,true);
  // 양 끝에 매단 작은 초롱
  const lamps=[],caps=[];for(const s of [-1,1]){lamps.push(part(lathe([[0,-.42],[.2,-.4],[.36,-.26],[.42,0],[.36,.26],[.2,.4],[0,.42]],22),{at:[s*3.6,.52,.05],color:'#ff6a3a',paint:(c,x,y)=>c.lerp(new T.Color('#fff2b0'),.8*(1-Math.min(1,Math.abs(y-.52)/.42)))}));for(const y of [.95,.09])caps.push(part(new T.CylinderGeometry(.18,.18,.08,14),{at:[s*3.6,y,.05],color:'#3a2430'}));}
  add(join(lamps),new T.MeshBasicMaterial({vertexColors:true}));add(join(caps),paintMat);
}
// ---- 등 세 개 ----
const face=draw=>paint(256,256,(g)=>{g.translate(128,128);draw(g);}),ring=(g,r,w,c)=>{g.beginPath();g.arc(0,0,r,0,TAU);g.lineWidth=w;g.strokeStyle=c;g.stroke();},disc=(g,r,stops)=>{const s=g.createRadialGradient(0,0,0,0,0,r);stops.forEach(([t,c])=>s.addColorStop(t,c));g.fillStyle=s;g.beginPath();g.arc(0,0,r,0,TAU);g.fill();};
const grain=(g,r,c)=>{g.fillStyle=c;for(let x=-r;x<=r;x+=11)for(let y=-r;y<=r;y+=11)if(x*x+y*y<r*r){g.beginPath();g.arc(x,y,3.4,0,TAU);g.fill();}};
const off=face(g=>{disc(g,128,[[0,'#4a3140'],[.7,'#2c1a2a'],[1,'#1c0f1d']]);grain(g,58,'#1c0f1d88');ring(g,92,7,'#7b5c6a');ring(g,66,4,'#5d4351');});
const hot=face(g=>{disc(g,128,[[0,'#ff9a6a'],[.32,'#ff3b22'],[.62,'#e01208'],[1,'#a30a08']]);grain(g,58,'#ffd0a0aa');ring(g,94,30,'#ff8a1f');ring(g,94,17,'#ffe25a');ring(g,66,5,'#ff7a4a');});
const go=face(g=>{disc(g,128,[[0,'#c9ffd0'],[.32,'#3df07f'],[.62,'#10b857'],[1,'#067a3a']]);grain(g,58,'#eafff0aa');ring(g,94,30,'#3fe07a');ring(g,94,17,'#d8ffb0');ring(g,66,5,'#9dffc0');});
const glow=paint(128,128,(g)=>{const s=g.createRadialGradient(64,64,10,64,64,63);s.addColorStop(0,'#ffffffb0');s.addColorStop(.35,'#ffffff66');s.addColorStop(1,'#ffffff00');g.fillStyle=s;g.fillRect(0,0,128,128);});
const R=.72,dome=surface(8,40,(u,v)=>[R*u*Math.cos(v*TAU),R*u*Math.sin(v*TAU),.16*(1-u*u)]);{const p=dome.attributes.position,uv=dome.attributes.uv;for(let i=0;i<p.count;i++)uv.setXY(i,p.getX(i)/R/2+.5,p.getY(i)/R/2+.5);}
add(join([-1,0,1].map(i=>part(new T.TorusGeometry(R+.03,.075,12,44),{at:[i*1.78,0,.63],color:'#8a7a86'}))),paintMat);
const lamps=[-1,0,1].map(i=>{
  const m=add(dome,new T.MeshBasicMaterial({map:off,side:T.DoubleSide,toneMapped:false}));m.position.set(i*1.78,0,.63);
  const h=add(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:glow,transparent:true,depthWrite:false,blending:T.AdditiveBlending,fog:false,toneMapped:false}));h.position.set(i*1.78,0,.86);h.renderOrder=5;return {m,h,on:0,age:9};
});
// 유리에 비친 빛
const sheen=add(new T.PlaneGeometry(5.5,1.58),new T.MeshBasicMaterial({map:paint(256,74,(g)=>{g.fillStyle='#ffffff26';g.beginPath();g.moveTo(26,0);g.lineTo(96,0);g.lineTo(58,74);g.lineTo(-12,74);g.fill();g.fillStyle='#ffffff16';g.beginPath();g.moveTo(112,0);g.lineTo(130,0);g.lineTo(92,74);g.lineTo(74,74);g.fill();}),transparent:true,depthWrite:false}));sheen.position.z=.84;
// ---- 초롱지기 ----
const keeperGuest=crowd.guest('ginkgo'),{root:keeper,swing}=keeperGuest;box.add(keeper);const FOOT=1.44,SIZE=.98;
let lit=-1,hop=9;
const UP=9,back=x=>1+2.2*(x-1)**3+1.2*(x-1)**2;
// t는 출발까지 남은 시간(음수)에서 출발 뒤(양수)로 흐른다.
return {root,maps:[off,hot,go],step(t,dt){
  if(t===null||t>1.6){root.visible=false;lit=-1;return;}
  root.visible=true;
  const n=t<-3?0:t<-2?1:t<-1?2:t<0?3:4;
  if(n!==lit){lamps.forEach((l,i)=>{const on=n===4?2:i<n?1:0;if(on!==l.on||lit<0){l.on=on;l.age=on?0:9;l.m.material.map=on===2?go:on?hot:off;l.h.material.color.set(on===2?'#3dff8e':'#ff4a1f');}});lit=n;hop=n?0:9;}
  for(const l of lamps){l.age+=dt;l.h.visible=l.on>0;const p=Math.exp(-l.age*5);l.h.scale.setScalar(3+p*(calm?0:2.6));l.h.material.opacity=l.on===2?.45+.5*p:.62+.38*p;}
  hop+=dt;
  const come=clamp((t+4.15)/.85),gone=Math.max(0,t-.22);
  root.position.y=spot.y+(calm?0:UP*(1-back(come)))+30*gone*gone;
  const sway=calm?0:Math.exp(-Math.max(0,t+3.5)*1.3)*.07;box.rotation.z=Math.sin((t+4)*5.2)*sway;box.position.y=calm?0:Math.sin(t*2.6)*.05;
  // 등이 켜질 때마다 폴짝, 출발에는 높이
  const high=lit===4?1:.42,len=lit===4?.62:.36,u=clamp(hop/len),j=calm?0:Math.sin(u*Math.PI)*high,land=calm?0:Math.exp(-Math.max(0,hop-len)*14)*(hop>len?1:0);
  keeperGuest.step(t,'signal',0,1,calm);keeper.position.y=FOOT+j;const wide=SIZE*(1+land*.12);keeper.scale.set(wide,SIZE*(1-land*.16+j*.08),wide);keeper.rotation.z=calm?0:Math.sin(t*3.1)*.04;keeper.rotation.y=calm?0:Math.sin(t*1.7)*.22+(lit===4?u*u*(3-2*u)*TAU:0);swing.rotation.z=calm?0:Math.sin(t*3.6)*.16+j*.5;
}};
};
