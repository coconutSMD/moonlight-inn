// 양궁 장면(고화질). 개발판·공개판의 index.html이 양궁을 시작할 때만 archery-kit.min.js와 함께 불러온다.
// 규칙·점수·바람·조작은 index.html의 playArchery가 맡고, 이 파일은 받은 상태를 그리기만 한다.
// 입체 숲을 낮은 해상도로 그려 도트로 키우고 외곽선을 얹는다(하이레즈 픽셀아트).
// 여관 주인은 게임이 옷을 겹친 256칸 그림을 받아 네 배로 곱게 다듬으므로 새 코스튬도 따로 준비할 것이 없다.
// archery-kit.min.js는 tools/archery-kit/에서 만든다.
window.createArcheryScene=function(canvas,options){
'use strict';
const {font='700 150px sans-serif',calm=false}=options||{};
const THREE=window.ArcheryKit,{EffectComposer,Pass,FullScreenQuad,UnrealBloomPass,OutputPass}=THREE;
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),TAU=Math.PI*2;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),mix=(a,b,t)=>a+(b-a)*t,ease=t=>{t=clamp(t);return t*t*(3-2*t);},out=t=>1-(1-clamp(t))**3;
let seed=7;const rnd=(a=1,b)=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;const r=seed/4294967296;return b===undefined?r*a:a+(b-a)*r;};
// 그래픽 가속이 없는 기기는 느리므로 만들지 않는다(부른 쪽이 기존 2D 장면을 쓴다).
const gl=canvas.getContext('webgl2',{antialias:false,alpha:false,powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});
if(!gl)throw Error('webgl2');
// 브라우저가 CPU로 흉내 낸 WebGL도 위 조건을 통과할 때가 있어 이름으로 한 번 더 거른다.
const gpu=gl.getExtension('WEBGL_debug_renderer_info');
if(/swiftshader|llvmpipe|softpipe|software|basic render/i.test(gl.getParameter(gpu?gpu.UNMASKED_RENDERER_WEBGL:gl.RENDERER))){gl.getExtension('WEBGL_lose_context')?.loseContext();throw Error('software');}
const renderer=new THREE.WebGLRenderer({canvas,context:gl,antialias:false});
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(40,1,.05,160);
const wave={value:0};
// ---- 재료 ----
const ramp=new THREE.DataTexture(new Uint8Array([70,112,168,214,255]),5,1,THREE.RedFormat);ramp.minFilter=ramp.magFilter=THREE.NearestFilter;ramp.needsUpdate=true;
const toon=(color,o={})=>new THREE.MeshToonMaterial({color,gradientMap:ramp,...o});
const canvasTex=(w,h,draw)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t;};
const mesh=(geo,mat,at,parent=scene,shadow=true)=>{const m=new THREE.Mesh(geo,mat);if(at)m.position.set(...at);m.castShadow=m.receiveShadow=shadow;parent.add(m);return m;};
function tube(points,r,mat,parent,taper=0){
  const curve=new THREE.CatmullRomCurve3(points.map(p=>V(...p))),g=new THREE.TubeGeometry(curve,18,r,9,false),p=g.attributes.position,uv=g.attributes.uv,c=V(),q=V();
  if(taper)for(let i=0;i<p.count;i++){curve.getPointAt(clamp(uv.getX(i)),c);q.fromBufferAttribute(p,i).sub(c).multiplyScalar(1-taper*uv.getX(i)).add(c);p.setXYZ(i,q.x,q.y,q.z);}
  g.computeVertexNormals();return mesh(g,mat,null,parent);
}
// 바람에 흔들리는 잎·풀. sway 값이 클수록 많이 움직인다.
function swaying(mat){
  mat.onBeforeCompile=s=>{
    s.uniforms.wave=wave;
    s.vertexShader='uniform float wave;attribute float sway;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfloat w=sin(wave*1.7+position.x*.7+position.z*.9)+.5*sin(wave*3.9+position.x*2.3+position.y*3.);transformed+=vec3(w,.25*w,.6*w)*sway;');
    s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>',THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0','1.0'));
  };return mat;
}
// ---- 땅 ----
const pathAt=x=>.55*Math.sin(x*.32);
const dirt=(x,z)=>Math.max(1-Math.abs(z-pathAt(x))/(1.9+.35*Math.sin(x*1.7)),1-Math.hypot(x-18,z)/4,1-Math.hypot(x,z)/3.1);
{
  const tex=canvasTex(2048,1536,(g,w,h)=>{
    const X=x=>(x+16)/48*w,Z=z=>(z+18)/36*h,S=w/48;
    g.fillStyle='#6f8a2c';g.fillRect(0,0,w,h);
    for(let i=0;i<5200;i++){g.fillStyle=['#7f9a30','#5d7a29','#8fa838','#4f6d28','#a0ae42'][i%5]+'66';g.beginPath();g.ellipse(rnd(w),rnd(h),rnd(4,24),rnd(3,11),rnd(3),0,TAU);g.fill();}
    for(const [col,grow] of [['#5c4a21',.34],['#8f4f28',.16],['#c67a42',0],['#d8925a',-.55]])for(let x=-16;x<32;x+=.16){g.fillStyle=col;const r=2+.35*Math.sin(x*1.7)+grow+rnd(-.16,.16);g.beginPath();g.ellipse(X(x),Z(pathAt(x)),S*.5,S*r*.8,0,0,TAU);g.fill();}
    for(const [cx,r] of [[18,3.3],[0,2.6]])for(const [col,k] of [['#8f4f28',1.06],['#c67a42',.98],['#d8925a',.68]])for(let a=0;a<TAU;a+=.12){g.fillStyle=col;g.beginPath();g.arc(X(cx+Math.cos(a)*r*k*.55),Z(Math.sin(a)*r*k*.55),S*r*k*.45*rnd(.92,1.05),0,TAU);g.fill();}
    for(let i=0;i<5200;i++){const x=rnd(-16,32),z=rnd(-4,4);if(dirt(x,z)<.16)continue;g.fillStyle=['#a85f33','#e5a66b','#b56b3a','#f0b981'][i%4]+'88';g.beginPath();g.ellipse(X(x),Z(z),rnd(1,8),rnd(1,3),0,0,TAU);g.fill();}
  });
  const g=new THREE.PlaneGeometry(48,36,96,72);g.rotateX(-Math.PI/2);g.translate(8,0,0);
  const p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),z=p.getZ(i),d=dirt(x,z);p.setY(i,(d>0?-.04*d:.10*Math.sin(x*.9)*Math.cos(z*.8)+Math.min(1.5,Math.max(0,Math.abs(z)-6)*.13)));}
  g.computeVertexNormals();mesh(g,toon('#fff',{map:tex}),null).castShadow=false;
}
const groundY=(x,z)=>dirt(x,z)>0?-.03:.10*Math.sin(x*.9)*Math.cos(z*.8)+Math.min(1.5,Math.max(0,Math.abs(z)-6)*.13);
// ---- 풀과 꽃 ----
{
  const pos=[],nor=[],col=[],sway=[],c=new THREE.Color(),greens=['#93ad37','#728f2d','#aebc4a','#58792c','#c3bd55'];
  const blade=(x,y,z,h,w,a,tint)=>{
    const dx=Math.cos(a)*w,dz=Math.sin(a)*w,lean=rnd(-.35,.35)*h;
    for(const [px,py,pz,s] of [[x-dx,y,z-dz,0],[x+dx,y,z+dz,0],[x+lean,y+h,z+lean*.5,1]]){pos.push(px,py,pz);nor.push(0,1,.25);sway.push(s*h*.10);c.set(tint).multiplyScalar(s?1.12:.5);col.push(c.r,c.g,c.b);}
  };
  for(let i=0;i<21000;i++){const x=rnd(-9,28),z=rnd(-10,9),d=dirt(x,z);if(d>.03&&rnd()>.02||d<-.9&&rnd()>.62)continue;blade(x,groundY(x,z)-.02,z,rnd(.09,.26)*(d>-.3?1.15:1),rnd(.012,.028),rnd(3.14),greens[i%5]);}
  for(let i=0;i<130;i++){ // 꽃
    const x=rnd(-7,26),z=rnd(-6,6);if(dirt(x,z)>-.08)continue;const y=groundY(x,z)+rnd(.16,.3),t=['#ffd95c','#ff9db1','#fff6e0','#f4703f'][i%4],r=rnd(.03,.05);
    blade(x,groundY(x,z),z,y-groundY(x,z),.012,0,'#6a8a30');
    for(let k=0;k<5;k++){const a=k/5*TAU,b=a+.75;for(const [px,py,pz] of [[x,y,z],[x+Math.cos(a)*r*1.5,y+.03,z+Math.sin(a)*r*1.5],[x+Math.cos(b)*r*1.5,y+.03,z+Math.sin(b)*r*1.5]]){pos.push(px,py,pz);nor.push(0,1,0);sway.push(.02);c.set(t);col.push(c.r,c.g,c.b);}}
  }
  const g=new THREE.BufferGeometry();for(const [n,a,k] of [['position',pos,3],['normal',nor,3],['color',col,3],['sway',sway,1]])g.setAttribute(n,new THREE.Float32BufferAttribute(a,k));
  mesh(g,swaying(toon('#fff',{vertexColors:true,side:THREE.DoubleSide})),null).castShadow=false;
}
// ---- 나무 ----
const bark=toon('#735038'),barkDark=toon('#503829');
const leafTex=canvasTex(128,128,g=>{for(let i=0;i<40;i++){g.save();const a=rnd(TAU),r=rnd(0,45);g.translate(64+Math.cos(a)*r,64+Math.sin(a)*r);g.rotate(rnd(TAU));const v=Math.round(rnd(214,255));g.fillStyle='rgb('+v+','+v+','+v+')';g.beginPath();g.moveTo(-15,0);g.quadraticCurveTo(0,-12,15,0);g.quadraticCurveTo(0,12,-15,0);g.fill();g.restore();}});
const leaf={pos:[],nor:[],uv:[],col:[],sway:[],idx:[]};
function puff(cx,cy,cz,r,tone,n=Math.round(70*r*r+26)){
  const c=new THREE.Color(),q=new THREE.Quaternion(),d=V(),a=V(),b=V(),hue=tone;
  for(let i=0;i<n;i++){
    const y=1-2*(i+.5)/n,k=Math.sqrt(1-y*y),t=i*2.39996;d.set(Math.cos(t)*k,y,Math.sin(t)*k);if(d.y<-.72)continue;
    const R=r*rnd(.72,1.02),s=rnd(.30,.44)*(.55+r*.42),o=[cx+d.x*R,cy+d.y*R*.82,cz+d.z*R];
    q.setFromUnitVectors(V(0,0,1),V(d.x+rnd(-.5,.5),d.y+rnd(-.4,.5),d.z+rnd(-.5,.5)).normalize());
    a.set(Math.cos(t*3),Math.sin(t*3),0).applyQuaternion(q).multiplyScalar(s);b.set(-Math.sin(t*3),Math.cos(t*3),0).applyQuaternion(q).multiplyScalar(s);
    const v=leaf.pos.length/3;
    for(const [u,w] of [[-1,-1],[1,-1],[1,1],[-1,1]]){leaf.pos.push(o[0]+a.x*u+b.x*w,o[1]+a.y*u+b.y*w,o[2]+a.z*u+b.z*w);leaf.nor.push(d.x,d.y*.9+.25,d.z);leaf.uv.push((u+1)/2,(w+1)/2);leaf.sway.push(.022*r);
      c.set(hue[d.y>.35?2:d.y>-.15?1:0]).multiplyScalar(rnd(.92,1.08));leaf.col.push(c.r,c.g,c.b);}
    leaf.idx.push(v,v+1,v+2,v,v+2,v+3);
  }
}
const tones=[['#3e5f2b','#6d8c30','#a9b942'],['#355a35','#5a8238','#8fae45'],['#6d6325','#a08e2e','#d7bd4a'],['#7c4a22','#c0742c','#eba53f']];
function tree(x,z,s=1,k=0){
  const y=groundY(x,z)-.1,h=rnd(2.5,3.6)*s,bend=rnd(-.5,.5),t=tones[k];
  tube([[x-.1,y,z],[x+bend*.3,y+h*.4,z+rnd(-.1,.1)],[x+bend,y+h,z]],.34*s,bark,scene,.55);
  for(let i=0;i<5;i++){const a=i/5*TAU+rnd(.5);tube([[x+Math.cos(a)*.75*s,y-.02,z+Math.sin(a)*.75*s],[x+Math.cos(a)*.3*s,y+.14*s,z+Math.sin(a)*.3*s],[x,y+.65*s,z]],.09*s,barkDark,scene);}
  tube([[x+bend*.6,y+h*.62,z],[x+bend+.6*s,y+h*.95,z+.3]],.13*s,bark,scene,.5);
  puff(x+bend,y+h+.75*s,z,1.5*s,t);
  for(let i=0;i<5;i++){const a=i/5*TAU+rnd(.8);puff(x+bend+Math.cos(a)*1.25*s,y+h+rnd(-.15,.8)*s,z+Math.sin(a)*1.1*s,rnd(.8,1.12)*s,t);}
}
for(const [x,z,s,k] of [[-7.5,-5.6,1.15,0],[-3.4,-6.6,1.1,1],[1.6,-5.4,1.0,2],[5.6,-6.9,1.2,0],[9.6,-5.6,1.05,1],[13.6,-6.4,1.2,3],[17.6,-5.7,1.0,0],[22.4,-5.0,1.15,1],[25.2,-2.2,1.25,0],[26.6,1.8,1.3,2],[24.6,5.2,1.15,1],[20.2,7.0,1.05,3],[14.2,8.4,1.1,0],[7,9.4,1.1,1],[-1,9.6,1.1,0],[-9,6.8,1.1,2],[-12,0,1.2,1],[29,-.2,1.4,1],[29,5,1.4,0],[28.6,-6,1.4,0],[2,-10,1.4,0],[8,-10.5,1.4,1],[15,-10.4,1.4,0],[21,-9.6,1.4,2],[-5,-10,1.4,1]])tree(x,z,s,k);
for(let i=0;i<64;i++){const side=i%3,x=side===2?rnd(22,25):rnd(-9,24),z=side===2?rnd(-5,5):side?rnd(4.8,6.6):rnd(-5.2,-3.4);puff(x,groundY(x,z)+.18,z,rnd(.36,.72),tones[i%7===0?3:i%4===0?2:i%2]);}
// 뒤쪽 숲: 덤불 벽과 어두운 나무를 겹쳐 깊이를 만든다
const deep=[['#2c4a2b','#46692f','#6f8c39'],['#29463a','#3f6644','#64894b'],['#4e5226','#77762f','#a3993f']];
for(let i=0;i<34;i++){const x=-15+i*1.02,z=-11.2-(i%3)*.9;puff(x,groundY(x,-9)+rnd(.5,1.1),z,rnd(1.2,1.8),deep[i%3],80);puff(x+.4,rnd(3.8,5.4),z-1.6,rnd(1.7,2.4),deep[(i+1)%3],90);}
for(let i=0;i<20;i++){const z=-11+i*1.1,x=30.5+(i%3)*.8;puff(x,rnd(.9,1.6),z,rnd(1.3,1.9),deep[i%3],80);puff(x+1.6,rnd(4,5.6),z,rnd(1.8,2.5),deep[(i+1)%3],90);}
for(let i=0;i<30;i++){const x=-13+i*1.35;puff(x,groundY(x,8.5)+rnd(.3,.7),8.3+rnd(.9),rnd(.9,1.3),deep[i%3],56);puff(x,rnd(2.6,4.6),12.6,rnd(2,2.6),deep[(i+1)%3],80);if(x>7)puff(x,groundY(x,-8)+rnd(.3,.7),-7.7-rnd(.8),rnd(.8,1.2),deep[(i+2)%3],50);}
for(let i=0;i<15;i++){const x=-14+i*2.3;tube([[x,.4,-12.6],[x+rnd(-.3,.3),3,-12.6],[x+rnd(-.5,.5),6,-12.8]],rnd(.18,.3),barkDark,scene,.3);}
{
  const g=new THREE.BufferGeometry();for(const [n,a,k] of [['position',leaf.pos,3],['normal',leaf.nor,3],['uv',leaf.uv,2],['color',leaf.col,3],['sway',leaf.sway,1]])g.setAttribute(n,new THREE.Float32BufferAttribute(a,k));
  g.setIndex(leaf.idx);mesh(g,swaying(toon('#fff',{map:leafTex,alphaTest:.5,vertexColors:true,side:THREE.DoubleSide})),null);
}
// ---- 바위·버섯·깃발·등불 ----
const rockMat=toon('#fff',{vertexColors:true,});
function rock(x,z,s){
  const g=new THREE.IcosahedronGeometry(1,2),p=g.attributes.position,col=[],c=new THREE.Color(),v=V();
  for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const n=1+.16*Math.sin(v.x*4+x)+.12*Math.cos(v.z*5+z)+.1*Math.sin(v.y*6);v.multiplyScalar(n);p.setXYZ(i,v.x,v.y*.8,v.z);c.set(v.y>.42?'#8aa03a':v.y>.05?'#b9a58d':'#8b7a70');col.push(c.r,c.g,c.b);}
  g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));g.computeVertexNormals();mesh(g,rockMat,[x,groundY(x,z)+.3*s,z]).scale.setScalar(s);
}
for(const [x,z,s] of [[21.4,-2.9,.9],[22.3,-2.1,.55],[21.6,3.1,.75],[5.2,-3.3,.6],[6.1,-3.7,.9],[-3.6,-3.4,.7],[12.2,3.4,.5],[15.6,-1.9,.13],[9,1.4,.12],[-1.8,1.6,.14],[16.2,1.8,.17]])rock(x,z,s);
for(let i=0;i<16;i++){const x=rnd(-4,23),z=rnd(1)>.5?rnd(-3.6,-2.6):rnd(2.7,3.8),s=rnd(.6,1.2),y=groundY(x,z);mesh(new THREE.CylinderGeometry(.03*s,.045*s,.16*s,7),toon('#f3e1c4'),[x,y+.07*s,z]);mesh(new THREE.SphereGeometry(.1*s,12,6,0,TAU,0,1.5),toon(i%2?'#d9472c':'#e3a03b'),[x,y+.13*s,z]);}
const lampMat=new THREE.MeshBasicMaterial({color:'#ffb545'}),iron=toon('#3b2a24'),lamps=[];
function lantern(x,z,dir){
  const y=groundY(x,z),wood=toon('#8a4c28');
  tube([[x,y-.1,z],[x+.03,y+1.2,z],[x,y+2.25,z]],.07,wood);tube([[x,y+2.1,z],[x+dir*.3,y+2.24,z],[x+dir*.55,y+2.16,z]],.04,wood);
  const l=new THREE.Group();l.position.set(x+dir*.5,y+1.82,z);scene.add(l);
  mesh(new THREE.CylinderGeometry(.1,.1,.22,6),lampMat,[0,0,0],l,false);mesh(new THREE.ConeGeometry(.17,.13,6),iron,[0,.18,0],l);mesh(new THREE.CylinderGeometry(.13,.13,.04,6),iron,[0,-.13,0],l);
  for(let i=0;i<6;i++)mesh(new THREE.BoxGeometry(.016,.24,.016),iron,[Math.cos(i/6*TAU)*.105,0,Math.sin(i/6*TAU)*.105],l);
  const p=new THREE.PointLight('#ff9d3c',0,7,1.6);l.add(p);lamps.push(p);
}
lantern(-2.3,-2.4,1);lantern(20.1,-2.35,-1);lantern(20.1,2.5,-1);
const flags=[];
{ // 나무 사이에 건 깃발 줄
  const line=(a,b,n)=>{const pts=Array.from({length:n+1},(_,i)=>{const t=i/n;return V(mix(a[0],b[0],t),mix(a[1],b[1],t)-Math.sin(t*Math.PI)*.55,mix(a[2],b[2],t));});tube(pts.map(p=>[p.x,p.y,p.z]),.014,toon('#5b3a26'));
    for(let i=1;i<n;i++){const s=new THREE.Shape([new THREE.Vector2(-.13,0),new THREE.Vector2(.13,0),new THREE.Vector2(0,-.34)]);const m=mesh(new THREE.ShapeGeometry(s),toon(['#d9402e','#f2b53a','#f5e6c6','#3f86a3'][i%4],{side:THREE.DoubleSide}),pts[i].toArray());m.rotation.y=Math.atan2(-(b[2]-a[2]),b[0]-a[0]);flags.push(m);}};
  line([-3.6,3.0,-4.6],[5.2,3.1,-4.8],15);line([5.2,3.1,-4.8],[13.4,3.1,-4.6],14);line([22.8,3.2,-4.2],[23.6,3.2,4.6],15);
}
// ---- 과녁 ----
const target=new THREE.Group();target.position.set(18,1.42,0);scene.add(target);
const R=.92,board=new THREE.Group();target.add(board);
{
  const face=canvasTex(1024,1024,(g,w)=>{
    const c=w/2,cols=['#f4ead2','#f4ead2','#363244','#363244','#3a86bd','#3a86bd','#d43f35','#d43f35','#f6c437','#f6c437'];
    g.fillStyle='#e8dbbd';g.fillRect(0,0,w,w);
    cols.forEach((col,i)=>{g.fillStyle=col;g.beginPath();g.arc(c,c,c*(1-i/10),0,TAU);g.fill();g.lineWidth=3;g.strokeStyle=i>1&&i<4?'#ffffff66':'#3a241a88';g.stroke();});
    g.beginPath();g.arc(c,c,c*.045,0,TAU);g.stroke();
    for(let i=0;i<2600;i++){g.fillStyle=i%2?'#ffffff12':'#00000012';g.fillRect(rnd(w),rnd(w),rnd(8,70),rnd(1,3));}
    for(let i=0;i<46;i++){const a=rnd(TAU),r=rnd(c*.05,c*.8);g.fillStyle='#22130caa';g.beginPath();g.arc(c+Math.cos(a)*r,c+Math.sin(a)*r,rnd(2,5),0,TAU);g.fill();}
    const v=g.createRadialGradient(c*.7,c*.6,c*.2,c,c,c);v.addColorStop(0,'#fff2');v.addColorStop(1,'#3a1a0a44');g.fillStyle=v;g.fillRect(0,0,w,w);
  });
  const f=mesh(new THREE.CircleGeometry(R,72),toon('#fff',{map:face}),[-.17,0,0],board);f.rotation.y=-Math.PI/2;f.castShadow=false;
  const straw=['#d9a647','#c48f38','#e6bb62'].map(c=>toon(c));
  for(let k=0;k<4;k++){const t=mesh(new THREE.TorusGeometry(R+.05,.075,10,72),straw[k%3],[-.13+k*.1,0,0],board);t.rotation.y=Math.PI/2;}
  const back=mesh(new THREE.CylinderGeometry(R+.02,R+.02,.34,48),straw[1],[.02,0,0],board);back.rotation.z=Math.PI/2;
  for(let i=0;i<22;i++){const a=i/22*TAU,m=mesh(new THREE.TorusGeometry(.115,.022,6,14),toon('#8c3f25'),[.02,Math.sin(a)*(R+.06),Math.cos(a)*(R+.06)],board);m.scale.set(1,1,2);m.rotation.set(-a,0,0);m.scale.x=2;}
  for(let i=0;i<90;i++){const a=rnd(TAU),m=mesh(new THREE.CylinderGeometry(.005,.004,rnd(.1,.2),4),straw[i%3],[rnd(-.16,.16),Math.sin(a)*(R+.13),Math.cos(a)*(R+.13)],board);m.rotation.set(-a+rnd(-.7,.7)+Math.PI/2,0,rnd(-.5,.5));}
  const wood=toon('#a05a2c');
  for(const [z,x] of [[-.8,-.1],[.8,-.1],[0,.95]])tube([[18+x*.4+.1,2.72-(z?0:.2),z*.12],[18+x+.1,-.08,z*1.12]],.07,wood);
  tube([[17.98,.52,-.86],[17.98,.52,.86]],.055,wood);
}
const arrowMats={shaft:toon('#d9a765'),tip:toon('#dfe7ee'),red:toon('#d8392b',{side:THREE.DoubleSide}),cream:toon('#fff0d4',{side:THREE.DoubleSide})};
function makeArrow(s=1){ // 촉이 원점, 오른쪽(+x)을 향한다
  const g=new THREE.Group();const sh=mesh(new THREE.CylinderGeometry(.017,.017,1,8),arrowMats.shaft,[-.56,0,0],g);sh.rotation.z=Math.PI/2;
  const t=mesh(new THREE.ConeGeometry(.036,.13,8),arrowMats.tip,[-.055,0,0],g);t.rotation.z=-Math.PI/2;
  const fin=new THREE.Shape([new THREE.Vector2(0,0),new THREE.Vector2(-.3,0),new THREE.Vector2(-.34,.1),new THREE.Vector2(-.1,.085)]);
  for(let i=0;i<3;i++){const m=mesh(new THREE.ShapeGeometry(fin),i?arrowMats.red:arrowMats.cream,[-.7,0,0],g);m.rotation.x=i/3*TAU;}
  mesh(new THREE.SphereGeometry(.027,8,6),arrowMats.red,[-1.07,0,0],g);g.scale.setScalar(s);return g;
}
// ---- 여관 주인 ----
const tall=1.95/144,CELL=608,COLS=6;
const hero=new THREE.Group();scene.add(hero);
const heroMat=new THREE.MeshLambertMaterial({alphaTest:.5,side:THREE.DoubleSide,depthTest:false,emissive:'#fff',emissiveIntensity:.34});
const heroMesh=mesh(new THREE.PlaneGeometry(152*tall,152*tall),heroMat,[.04,1.95-.2-76*tall,0],hero);heroMesh.receiveShadow=false;
// 주인은 거친 배경(ScenePass의 low)에 섞지 않고 화면 해상도 그대로 그린다. 앞에 놓인 풀에는 배경의 깊이로 가려진다. 그림자는 보이지 않는 짝이 만든다.
const heroShade=mesh(heroMesh.geometry,new THREE.MeshBasicMaterial({alphaTest:.5,side:THREE.DoubleSide,colorWrite:false,depthWrite:false}),heroMesh.position.toArray(),hero);heroShade.receiveShadow=false;
heroMesh.castShadow=false;heroMesh.layers.set(1);
const heroDepth={value:null},heroSize={value:new THREE.Vector2(1,1)};
heroMat.onBeforeCompile=sh=>{
  sh.uniforms.sceneDepth=heroDepth;sh.uniforms.screen=heroSize;
  sh.fragmentShader='uniform sampler2D sceneDepth;uniform vec2 screen;\n'+sh.fragmentShader.replace('void main() {','void main() {\nif(texture2D(sceneDepth,gl_FragCoord.xy/screen).x<gl_FragCoord.z-.0004)discard;');
};
let sheet=null,frameCount=1,armed=false;
// 활·시위·화살을 자세(j) 위에 그린다. 좌표는 128칸 그림의 칸이고 g에는 이미 배율이 걸려 있다.
function drawBow(g,j){
  const [gx,gy]=j.grip,[nx,ny]=j.nock,bend=6+7*j.pull,L=30.5-1.5*j.pull,INK='#33170f';
  const tips=[-1,1].map(s=>[gx-bend-3,gy+s*L]);
  // 시위
  for(const [w,col] of [[1.7,'#4a2a1c'],[.75,'#fff4d6']]){g.strokeStyle=col;g.lineWidth=w;g.lineCap='round';g.beginPath();g.moveTo(...tips[0]);g.lineTo(nx,ny);g.lineTo(...tips[1]);g.stroke();}
  // 활: 손잡이는 굵고 끝은 가늘며 끝이 앞으로 살짝 말린다
  for(const s of [-1,1]){
    const P=t=>{const q=1-t,p0=[gx+.5,gy],p1=[gx+8,gy+s*L*.42],p2=[gx-1.5-bend*.3,gy+s*L*.86],p3=[tips[0][0]-.3,gy+s*(L+.6)];return [0,1].map(i=>q*q*q*p0[i]+3*q*q*t*p1[i]+3*q*t*t*p2[i]+t*t*t*p3[i]);};
    const limb=(w0,w1,shift,col,a=0,b=1)=>{const l=[],r=[];for(let i=0;i<=40;i++){const t=a+(b-a)*i/40,p=P(t),q=P(Math.min(1,t+.01)),z=P(Math.max(0,t-.01)),dx=q[0]-z[0],dy=q[1]-z[1],m=Math.hypot(dx,dy),u=[-dy/m*s,dx/m*s],w=(w0+(w1-w0)*t)/2;l.push([p[0]-u[0]*(w+shift),p[1]-u[1]*(w+shift)]);r.push([p[0]+u[0]*(w-shift),p[1]+u[1]*(w-shift)]);}
      g.fillStyle=col;g.beginPath();for(const p of [...l,...r.reverse()])g.lineTo(...p);g.fill();};
    g.lineCap='round';g.strokeStyle=INK;g.lineWidth=3;const e0=P(1),e1=[e0[0]+3.2,e0[1]+s*3.4];g.beginPath();g.moveTo(...e0);g.quadraticCurveTo(e0[0]-.6,e0[1]+s*2.6,...e1);g.stroke();
    limb(6.4,3.2,0,INK);limb(4.6,1.7,0,'#8f4a24');limb(1.9,.7,1.05,'#d98d4a');limb(.7,.3,1.5,'#ffd08a',.08,.86);limb(1.1,.5,-1.5,'#5e2b17');
    g.strokeStyle='#a4592c';g.lineWidth=1.4;g.beginPath();g.moveTo(...e0);g.quadraticCurveTo(e0[0]-.6,e0[1]+s*2.6,...e1);g.stroke();
    for(const t of [.3,.36,.9]){const p=P(t),q=P(t+.02),m=Math.hypot(q[0]-p[0],q[1]-p[1]),u=[-(q[1]-p[1])/m,(q[0]-p[0])/m],w=3-t*1.2;for(const [lw,col] of [[1.9,INK],[1.1,'#f2bd45']]){g.strokeStyle=col;g.lineWidth=lw;g.lineCap='butt';g.beginPath();g.moveTo(p[0]-u[0]*w,p[1]-u[1]*w);g.lineTo(p[0]+u[0]*w,p[1]+u[1]*w);g.stroke();}}
  }
  // 화살: 촉은 시위에서 47칸 앞
  const tx=nx+47;g.fillStyle=INK;g.fillRect(nx-1.2,ny-1.35,47,2.7);g.fillStyle='#e2b272';g.fillRect(nx-.6,ny-.65,45,1.3);g.fillStyle='#fff0c4';g.fillRect(nx-.6,ny-.65,45,.45);
  const shape=(pts,col,lw)=>{g.beginPath();for(const p of pts)g.lineTo(...p);g.closePath();g.strokeStyle=INK;g.lineWidth=lw;g.stroke();g.fillStyle=col;g.fill();};
  shape([[tx+2.6,ny],[tx-3.4,ny-2.7],[tx-2,ny],[tx-3.4,ny+2.7]],'#c3ced9',1.3);g.fillStyle='#fff';g.beginPath();g.moveTo(tx+2.2,ny-.1);g.lineTo(tx-2.9,ny-2.2);g.lineTo(tx-1.8,ny-.1);g.fill();
  for(const s of [-1,1]){shape([[nx+2.5,ny+s*.7],[nx+12.5,ny+s*.7],[nx+9.6,ny+s*3.6],[nx+.8,ny+s*3.9]],s<0?'#fff1d8':'#e0432f',1);g.strokeStyle=s<0?'#d9b68c':'#96221c';g.lineWidth=.35;for(let i=0;i<4;i++){g.beginPath();g.moveTo(nx+4.4+i*2,ny+s*.9);g.lineTo(nx+2.6+i*2,ny+s*3.4);g.stroke();}}
}
// 예전 256칸 도트는 두 배로 또렷하게 키운다. 새 모습은 처음부터 512칸이다.
function refine(figure){
  if(figure.width===512)return figure;
  const c=document.createElement('canvas');c.width=c.height=512;
  const g=c.getContext('2d');g.imageSmoothingEnabled=false;g.drawImage(figure,0,0,512,512);return c;
}
// figures: 자세별 정사각 그림(256칸이나 512칸), steps: archerJoints 목록. 활의 좌표는 128칸이라 그림을 그 크기로 놓는다.
async function dress({figures,steps}){
  const rows=Math.ceil(figures.length/COLS),out=document.createElement('canvas');out.width=CELL*COLS;out.height=CELL*rows;
  const o=out.getContext('2d');
  const c=document.createElement('canvas');c.width=c.height=608;const g=c.getContext('2d');g.lineJoin='round';g.imageSmoothingEnabled=false;
  for(let n=0;n<figures.length;n++){
    const j=steps[n],big=refine(figures[n]);
    g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,608,608);g.drawImage(big,32,32,512,512);g.setTransform(4,0,0,4,32,32);
    // armed: 새 모습은 활과 화살이 그림에 들어 있다.
    if(!j.armed)drawBow(g,j);
    for(const [x,y] of j.armed?[]:[j.grip,j.nock]){g.save();g.beginPath();g.arc(x-.2,y+.1,4.75,0,TAU);g.clip();g.drawImage(big,0,0,128,128);g.restore();}
    o.drawImage(c,n%COLS*CELL,Math.floor(n/COLS)*CELL);
    if(n%3===2)await new Promise(r=>setTimeout(r));
  }
  sheet?.dispose();sheet=new THREE.CanvasTexture(out);sheet.colorSpace=THREE.SRGBColorSpace;sheet.anisotropy=8;sheet.repeat.set(1/COLS,1/rows);sheet.userData={rows};
  heroMat.map=heroMat.emissiveMap=heroShade.material.map=sheet;heroMat.needsUpdate=heroShade.material.needsUpdate=true;frameCount=figures.length;armed=Boolean(steps[0].armed);
}
function pose(t){
  if(!sheet)return;
  if(armed){t=clamp((t-.1)/.6);t=t*t*(3-2*t);}// 새 모습은 멈춰 서 있다가 당기고, 끝까지 당긴 채 버틴다
  const n=Math.min(frameCount-1,Math.floor(clamp(t)*(frameCount-.01))),rows=sheet.userData.rows;
  sheet.offset.set(n%COLS/COLS,1-(Math.floor(n/COLS)+1)/rows);
}
// ---- 빛과 하늘 ----
const sun=new THREE.DirectionalLight('#fff',3);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0006;sun.shadow.normalBias=.03;Object.assign(sun.shadow.camera,{left:-17,right:17,top:12,bottom:-12,near:1,far:60});
const sky=new THREE.HemisphereLight('#fff','#642',1),rim=new THREE.DirectionalLight('#fff',1);rim.position.set(8,5,-10);scene.add(sun,sun.target,sky,rim);
for(const l of [sun,sky,rim,...lamps])l.layers.enable(1);
const dome=mesh(new THREE.SphereGeometry(90,32,16),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,uniforms:{a:{value:new THREE.Color()},b:{value:new THREE.Color()},night:{value:0}},vertexShader:'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 p;uniform vec3 a,b;uniform float night;float h(vec3 q){return fract(sin(dot(q,vec3(12.9,78.2,37.7)))*43758.5);}void main(){float t=smoothstep(-.02,.55,p.y);vec3 c=mix(b,a,t);vec3 q=floor(p*150.);c+=night*step(.9975,h(q))*t*1.3;gl_FragColor=vec4(c,1.);}'}),null,scene,false);
const beamTex=canvasTex(64,256,(g,w,h)=>{const a=g.createLinearGradient(0,0,0,h);a.addColorStop(0,'#fff');a.addColorStop(1,'#fff0');g.fillStyle=a;g.fillRect(0,0,w,h);g.globalCompositeOperation='destination-in';const b=g.createLinearGradient(0,0,w,0);b.addColorStop(0,'#fff0');b.addColorStop(.5,'#fff');b.addColorStop(1,'#fff0');g.fillStyle=b;g.fillRect(0,0,w,h);});
const beams=[[-2,-4.2,1.1],[1.5,-3.2,.8],[6.5,-4.3,1.4],[11,-3.6,1],[21.5,-2.8,1.3],[22.6,1.2,1.7],[21.8,3.6,.9]].map(([x,z,w],i)=>{const m=mesh(new THREE.PlaneGeometry(w,9),new THREE.MeshBasicMaterial({map:beamTex,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false}),[x,3.1,z],scene,false);m.rotation.set(0,x>15?-Math.PI/2:0,.42*(x>15?-.6:1));m.userData.i=i;return m;});
const TIMES={
  낮:{top:'#69b4e6',low:'#dff0d4',fog:'#c9ddb0',sun:'#fff0cf',sunK:3.1,at:[-8,13,7],hemi:'#cfe6ff',ground:'#7a5a30',hemiK:1.25,rim:'#ffe9a8',rimK:1.1,beam:.17,lamp:0,exp:1.05,bloom:.22},
  노을:{top:'#6d5a9e',low:'#ffc680',fog:'#e9b183',sun:'#ffc07c',sunK:3.0,at:[-10,8,7],hemi:'#b9b0ea',ground:'#6a4436',hemiK:1.25,rim:'#ff9a5e',rimK:2,beam:.26,lamp:5,exp:1.06,bloom:.34},
  밤:{top:'#0c1640',low:'#2f4f86',fog:'#223a66',sun:'#93b6ff',sunK:1.55,at:[-7,13,7],hemi:'#5674c4',ground:'#1f2140',hemiK:.85,rim:'#6fa0ff',rimK:1.4,beam:.12,lamp:9,exp:1.12,bloom:.55}};
let now=TIMES.낮;scene.fog=new THREE.Fog('#fff',14,46);
function setTime(name){
  const t=now=TIMES[name];dome.material.uniforms.a.value.set(t.top);dome.material.uniforms.b.value.set(t.low);dome.material.uniforms.night.value=name==='밤'?1:0;
  scene.fog.color.set(t.fog);sun.color.set(t.sun);sun.intensity=t.sunK;sky.color.set(t.hemi);sky.groundColor.set(t.ground);sky.intensity=t.hemiK;rim.color.set(t.rim);rim.intensity=t.rimK;
  for(const p of lamps)p.intensity=t.lamp;lampMat.color.set(t.lamp?'#ffb545':'#c98d45').multiplyScalar(t.lamp?1.6:1);renderer.toneMappingExposure=t.exp;bloom.strength=t.bloom;
  for(const b of beams)b.material.color.set(t.sun);
}
// ---- 입자 ----
const shapeTex=canvasTex(256,64,g=>{const a=g.createRadialGradient(32,32,0,32,32,31);a.addColorStop(0,'#fff');a.addColorStop(.25,'#fffc');a.addColorStop(1,'#fff0');g.fillStyle=a;g.fillRect(0,0,64,64);g.fillStyle='#fff';g.beginPath();g.moveTo(70,32);g.quadraticCurveTo(96,8,122,32);g.quadraticCurveTo(96,56,70,32);g.fill();g.fillRect(134,27,52,10);g.beginPath();for(let i=0;i<8;i++){const r=i%2?7:30,t=i/8*TAU;g.lineTo(224+Math.cos(t)*r,32+Math.sin(t)*r);}g.fill();});
const GLOW=0,LEAF=1,STRAW=2,STAR=3;
function pool(n,add){
  const g=new THREE.BufferGeometry(),a={position:3,color:4,info:3};for(const k in a)g.setAttribute(k,new THREE.BufferAttribute(new Float32Array(n*a[k]),a[k]));
  const m=new THREE.Points(g,new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:add?THREE.AdditiveBlending:THREE.NormalBlending,uniforms:{map:{value:shapeTex},h:{value:600}},vertexShader:'attribute vec4 color;attribute vec3 info;varying vec4 c;varying vec2 f;uniform float h;void main(){c=color;f=info.yz;vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=-p.z<1.3?0.:info.x*h*projectionMatrix[1][1]*.5/max(.1,-p.z);}',fragmentShader:'uniform sampler2D map;varying vec4 c;varying vec2 f;void main(){vec2 q=gl_PointCoord-.5;float s=sin(f.y),k=cos(f.y);q=vec2(q.x*k-q.y*s,q.x*s+q.y*k);if(max(abs(q.x),abs(q.y))>.49)discard;float a=texture2D(map,vec2((q.x+.5+f.x)/4.,.5-q.y)).a*c.a;if(a<.02)discard;gl_FragColor=vec4(c.rgb,a);}'}));
  m.frustumCulled=false;m.renderOrder=5;scene.add(m);return {m,list:[],n,add};
}
const glow=pool(700,true),bits=pool(700,false),tmp=new THREE.Color();
function emit(o){const p=o.add?glow:bits;if(p.list.length>=p.n)p.list.shift();p.list.push({v:V(),g:0,drag:0,life:1,age:0,size:.1,shape:0,rot:rnd(TAU),spin:0,alpha:1,...o,color:new THREE.Color(o.color)});}
function runPool(p,dt){
  p.list=p.list.filter(q=>(q.age+=dt)<q.life);const a=p.m.geometry.attributes;
  p.list.forEach((q,i)=>{const t=q.age/q.life;q.v.y-=q.g*dt;q.v.multiplyScalar(Math.max(0,1-q.drag*dt));q.at.addScaledVector(q.v,dt);if(q.wind){q.at.x+=dt*.25;q.at.z+=dt*(-.55+.5*Math.sin(q.rot+wave.value*2));}q.rot+=q.spin*dt;
    const f=q.fadeIn?Math.min(1,t*5,(1-t)*3):Math.min(1,(1-t)*2.2);a.position.setXYZ(i,q.at.x,q.at.y,q.at.z);a.color.setXYZW(i,q.color.r*(p.add?1.6:1),q.color.g*(p.add?1.6:1),q.color.b*(p.add?1.6:1),f*q.alpha);a.info.setXYZ(i,q.size*(q.shrink?1-t*.8:1),q.shape,q.rot);});
  p.m.geometry.setDrawRange(0,p.list.length);for(const k in a)a[k].needsUpdate=true;
}
let ambient=0;
// 떠다니는 잎과 반딧불. 바람이 불면 그쪽으로, 셀수록 빠르고 많이 날린다.
function air(dt,wind,aiming){
  const speed=wind?wind.speed:2,wz=wind?Math.cos(wind.angle):-.4,wy=wind?-Math.sin(wind.angle):-.3;
  ambient+=dt*(calm?2:aiming?5+speed*1.6:9);
  while(ambient>1){
    ambient--;const near=cam.position,x=near.x+(aiming?rnd(1.5,6):rnd(1,8)*.6-3),z=aiming?rnd(-3,3)-wz*1.2:rnd(-4,3),y=aiming?rnd(.2,2.9)-wy*.8:rnd(1.4,3.6);
    const v=aiming?V(rnd(-.1,.1),wy*speed*.26+rnd(-.12,.06),wz*speed*.26+rnd(-.08,.08)):V(.25,-.32,rnd(-.6,.1));
    if(now===TIMES.밤&&rnd()>.45)emit({add:true,at:V(x,rnd(.3,2.4),z),v:V(rnd(-.15,.15),rnd(-.05,.2),rnd(-.2,.2)),life:3.4,size:.09,color:'#d8ff6a',fadeIn:true});
    else if(aiming||rnd()>.45)emit({at:V(x,y,z),v,life:aiming?2.6:4,size:rnd(.06,.12),shape:LEAF,spin:rnd(-2,2)*(1+speed*.25),color:['#e8a53a','#b7bb45','#d9702f'][Math.floor(rnd(3))],fadeIn:true});
    else emit({add:true,at:V(x,rnd(.3,3),z),v:V(.05,.04,0),life:4,size:rnd(.02,.05),color:'#ffeeb0',fadeIn:true,alpha:.7});
  }
}
// ---- 점수 글자·고리·빛살·조준점 ----
const sticker=(w,h,add)=>{const m=mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({transparent:true,depthTest:false,depthWrite:false,fog:false,toneMapped:false,blending:add?THREE.AdditiveBlending:THREE.NormalBlending}),null,scene,false);m.renderOrder=add?8:10;m.visible=false;return m;};
const label=sticker(1.7,.85),labelDim=label.material.color.setScalar(.74),raysMesh=sticker(3.6,3.6,true),flash=sticker(1.8,1.8,true);
raysMesh.material.map=canvasTex(512,512,g=>{g.translate(256,256);for(let i=0;i<22;i++){g.rotate(TAU/22);const a=g.createLinearGradient(0,0,0,-250);a.addColorStop(0,'#fff');a.addColorStop(1,'#fff0');g.fillStyle=a;const w=i%2?9:22;g.beginPath();g.moveTo(-2,0);g.lineTo(-w,-250);g.lineTo(w,-250);g.lineTo(2,0);g.fill();}});
flash.material.map=canvasTex(128,128,g=>{const a=g.createRadialGradient(64,64,0,64,64,64);a.addColorStop(0,'#fff');a.addColorStop(.3,'#fffa');a.addColorStop(1,'#fff0');g.fillStyle=a;g.fillRect(0,0,128,128);});
const rings=Array.from({length:4},()=>{const m=mesh(new THREE.RingGeometry(.94,1,64),new THREE.MeshBasicMaterial({transparent:true,depthTest:false,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,fog:false}),null,scene,false);m.rotation.y=-Math.PI/2;m.visible=false;m.renderOrder=7;return m;});
const TIER={
  best:{fill:['#ffe86a','#ffb81c','#f0700c'],edge:'#7a2b06',glow:'#ffc53a',rays:1,shake:.055,rings:3,text:1.18},
  gold:{fill:['#ffdb62','#f7a51e','#d9690f'],edge:'#6b2a08',glow:'#ffb52e',rays:.5,shake:.035,rings:2,text:1.04},
  red:{fill:['#ff9a72','#f04a30','#b81420'],edge:'#4d0e12',glow:'#ff5a34',rays:0,shake:.028,rings:1,text:.96},
  blue:{fill:['#9be6ff','#34a6e0','#1557a0'],edge:'#0e2c4d',glow:'#4fc4ff',rays:0,shake:.018,rings:2,text:.9},
  dark:{fill:['#c4b0dc','#7f6aa3','#453463'],edge:'#1f1730',glow:'#8e78c0',rays:0,shake:.012,rings:0,text:.84},
  pale:{fill:['#fffaf0','#e6d5b2','#b89a6e'],edge:'#4b3520',glow:'#e8d5a8',rays:0,shake:.008,rings:0,text:.76},
  miss:{fill:['#e2e6ea','#a5adb5','#6d757e'],edge:'#22282e',glow:'#aab4bd',rays:0,shake:0,rings:0,text:.86}};
const tierOf=p=>p===10?'best':p===9?'gold':p>6?'red':p>4?'blue':p>2?'dark':p?'pale':'miss';
function writeLabel(text,t){label.material.map?.dispose();label.material.map=canvasTex(512,256,g=>{g.font=font;g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';g.shadowColor='#0008';g.shadowOffsetY=8;g.strokeStyle=t.edge;g.lineWidth=34;g.strokeText(text,256,134);g.shadowColor='transparent';g.strokeStyle='#fff';g.lineWidth=8;g.strokeText(text,256,134);const a=g.createLinearGradient(0,70,0,200);t.fill.forEach((c,i)=>a.addColorStop(i/2,c));g.fillStyle=a;g.fillText(text,256,134);{const c=document.createElement('canvas');c.width=170;c.height=85;const q=c.getContext('2d');q.drawImage(g.canvas,0,0,170,85);const d=q.getImageData(0,0,170,85);for(let i=3;i<d.data.length;i+=4)d.data[i]=d.data[i]>120?255:0;q.putImageData(d,0,0);g.shadowColor='transparent';g.imageSmoothingEnabled=false;g.clearRect(0,0,512,256);g.drawImage(c,0,0,512,256);}});label.material.map.magFilter=THREE.NearestFilter;label.material.needsUpdate=true;}
const sight=new THREE.Group();scene.add(sight);
{
  const m=(c,o=1)=>new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:o,depthTest:false,depthWrite:false,fog:false,toneMapped:false,side:THREE.DoubleSide}),add=(geo,mat,order)=>{const x=mesh(geo,mat,null,sight,false);x.renderOrder=order;return x;};
  sight.rotation.y=-Math.PI/2;sight.userData.ring=new THREE.Group();sight.add(sight.userData.ring);
  for(const [w,c,o] of [[.026,'#2c130a',8],[.012,'#fff4cf',9]]){const r=add(new THREE.RingGeometry(.2-w,.2+w,48),m(c),o);sight.userData.ring.add(r);for(let i=0;i<4;i++){const b=add(new THREE.PlaneGeometry(w*1.7,.12+(o===8?.02:0)),m(c),o);b.position.set(Math.sin(i*TAU/4)*.235,Math.cos(i*TAU/4)*.235,0);b.rotation.z=-i*TAU/4;sight.userData.ring.add(b);}}
  add(new THREE.CircleGeometry(.034,20),m('#2c130a'),8);sight.userData.dot=add(new THREE.CircleGeometry(.021,20),m('#ff4a33'),9);
}
for(const o of [label,raysMesh,flash,...rings])o.layers.set(1);sight.traverse(o=>o.layers.set(1));
const streaks=Array.from({length:10},()=>{const m=mesh(new THREE.PlaneGeometry(1,.012),new THREE.MeshBasicMaterial({color:'#fff',transparent:true,opacity:.0,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false}),null,scene,false);m.userData={a:rnd(TAU),r:rnd(.22,.9),p:rnd(1)};return m;});
// ---- 그리기 ----
class ScenePass extends Pass{
  constructor(){super();this.low=new THREE.WebGLRenderTarget(8,8,{type:THREE.HalfFloatType,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter,depthTexture:new THREE.DepthTexture(8,8)});
    this.fs=new FullScreenQuad(new THREE.ShaderMaterial({uniforms:{t:{value:null},d:{value:this.low.depthTexture},s:{value:new THREE.Vector2()},n:{value:.05},f:{value:160}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader:'varying vec2 u;uniform sampler2D t,d;uniform vec2 s;uniform float n,f;float z(vec2 p){float v=texture2D(d,p).x*2.-1.;return 2.*n*f/(f+n-v*(f-n));}float bayer(vec2 p){p=mod(p,4.);float a=mod(p.x+p.y*2.,4.)*4.+mod(p.x*2.+p.y*3.,4.);return a/16.-.47;}void main(){vec2 c=(floor(u*s)+.5)/s,e=1./s;vec3 k=texture2D(t,c).rgb;float o=z(c),m=0.;for(int i=0;i<4;i++){vec2 q=i==0?vec2(e.x,0.):i==1?vec2(-e.x,0.):i==2?vec2(0.,e.y):vec2(0.,-e.y);m=max(m,(z(c+q)-o)/o);}float l=smoothstep(.035,.09,m)*(1.-smoothstep(9.,24.,o));k*=mix(vec3(1.),vec3(.34,.22,.27),l);vec3 g=pow(max(k,0.),vec3(1./2.2));g=floor(g*20.+.5+bayer(floor(u*s))*.55)/20.;gl_FragColor=vec4(pow(g,vec3(2.2)),1.);}'}));}
  setSize(w,h){const p=Math.max(1,Math.round(h/480));this.low.setSize(Math.ceil(w/p),Math.ceil(h/p));this.fs.material.uniforms.s.value.set(w/p,h/p);this.lowH=Math.ceil(h/p);}
  render(r,write){const rt=this.low,u=this.fs.material.uniforms;for(const p of [glow,bits])p.m.material.uniforms.h.value=this.lowH;const tm=r.toneMapping;r.toneMapping=THREE.NoToneMapping;r.setRenderTarget(rt);cam.layers.set(0);r.clear();r.render(scene,cam);u.t.value=rt.texture;r.setRenderTarget(this.renderToScreen?null:write);this.fs.render(r);cam.layers.set(1);heroDepth.value=rt.depthTexture;const to=r.getRenderTarget();to?heroSize.value.set(to.width,to.height):r.getDrawingBufferSize(heroSize.value);const bg=r.autoClear,sh=r.shadowMap.autoUpdate;r.autoClear=false;r.shadowMap.autoUpdate=false;r.render(scene,cam);r.autoClear=bg;r.shadowMap.autoUpdate=sh;cam.layers.set(0);r.toneMapping=tm;}
}
ScenePass.prototype.needsSwap=true;
const composer=new EffectComposer(renderer),main=new ScenePass(),bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.3,.55,.86);
composer.addPass(main);composer.addPass(bloom);composer.addPass(new OutputPass());
let quality=1,width=1,height=1;
function resize(w=width,h=height){
  // 놀이 창을 통째로 키워 보여 주므로(fillSheet) 화면에 보이는 크기에 맞춰 촘촘하게 그린다.
  width=Math.max(1,w);height=Math.max(1,h);const drawn=canvas.getBoundingClientRect().width/canvas.offsetWidth||1,d=Math.min((devicePixelRatio||1)*drawn,2.2)*quality;
  renderer.setPixelRatio(d);renderer.setSize(width,height,false);composer.setPixelRatio(d);composer.setSize(width,height);cam.aspect=width/height;
}
// ---- 카메라와 진행 ----
// 과녁 좌표는 규칙과 같다: 가운데 (0,0), 반지름 1, x는 오른쪽, y는 아래가 +.
const R3=R,faceAt=p=>V(17.82,1.42-p.y*R3,p.x*R3),lerpV=(a,b,t)=>a.clone().lerp(b,t);
const missAt=p=>V(18.5,.02,(p.x<0?-1:1)*Math.max(1.4,Math.abs(p.x)*1.3));
const wide=()=>Math.max(1,1.5/cam.aspect);
const shot={pos:V(),look:V(),fov:40};
const setCam=(p,l,f)=>{shot.pos.copy(p);shot.look.copy(l);shot.fov=f;};
const aimCam=()=>[V(17.8-6.15*wide(),1.5,0),V(17.8,1.39,0),24];
const arrows=[];let flyer=null,shake=0,impactDone=false,lastPhase='',from=null,steady=0,wasAim=null;
// 시작 장면(t는 0~1): 숲을 지나 다가가며 활을 당기고, 과녁으로 날아가 조준 화면이 된다.
function introCam(t){
  const s=t*6.2;
  if(calm){setCam(V(.3,.95,2.9),V(.3,.86,0),38);return;}
  if(s<1.7){const k=ease(s/1.7);setCam(lerpV(V(-2.6,.55,5.4),V(-.6,.8,4.4),k),lerpV(V(1.2,1.5,-1),V(.4,.95,0),k),44);}
  else if(s<4){const k=ease((s-1.7)/2.3);setCam(lerpV(V(.35,.95,3.5),V(.3,.95,2.75),k),V(.3,.86,0),38);}
  else if(s<5.2){const k=ease((s-4)/1.2);setCam(lerpV(V(1.2,1,2.4),V(14.8,1.3,4.6),k**1.6),lerpV(V(1,.86,0),V(17.8,1.36,0),k**1.3),mix(30,34,k));}
  else{const k=out((s-5.2)/1),[p,l,f]=aimCam();setCam(lerpV(V(14.8,1.3,4.6),p,k),lerpV(V(17.8,1.36,0),l,k),mix(34,f,k));}
}
// 바람을 타고 휘는 화살의 자리. 과녁에 가까워질수록 많이 밀린다.
function flight(t,aim,end){
  const a=V(.9,.86,.1),b=faceAt(aim);
  return V(0,0,0).set(...['x','y','z'].map(k=>a[k]+(b[k]-a[k])*t+(end[k]-b[k])*t*t)).add(V(0,Math.sin(t*Math.PI)*.75,0));
}
function strike(points,at){
  const name=tierOf(points),t=TIER[name];shake=calm?0:t.shake;writeLabel(points?points+'점':'빗나감',t);
  const N=calm?.3:1,star=(n,o)=>{for(let i=0;i<n*N;i++)emit(o(i,n));};
  if(points){
    star(26,()=>({at:at.clone(),v:V(rnd(-2.6,-.6),rnd(-.8,2.4),rnd(-1.8,1.8)),g:5,life:rnd(.5,1),size:rnd(.05,.11),shape:STRAW,spin:rnd(-12,12),color:['#e6bb62','#c48f38','#fff0c8'][Math.floor(rnd(3))]}));
    const burst=(n,sp,o)=>star(n,(i)=>{const a=i/n*TAU+rnd(.25),s=sp*rnd(.55,1.15);return {add:true,at:at.clone(),v:V(rnd(-.8,-.1),Math.sin(a)*s,Math.cos(a)*s),drag:2.4,life:rnd(.6,1.15),size:rnd(.06,.13),shrink:true,color:t.glow,...o(i)};});
    if(name==='best'){burst(70,3.4,i=>({shape:i%3?GLOW:STAR,size:i%3?rnd(.06,.13):rnd(.14,.26),color:['#ffd23e','#fff3b0','#ff8a2a'][i%3],spin:4}));star(80,()=>({at:at.clone().add(V(-.3,rnd(.6,1.4),rnd(-1.5,1.5))),v:V(rnd(-.6,0),rnd(-.4,.9),rnd(-.7,.7)),g:1.1,drag:.6,life:rnd(1.2,2.2),size:rnd(.06,.11),shape:rnd()>.5?STRAW:LEAF,spin:rnd(-9,9),color:['#ff5b45','#ffd23e','#54c2ee','#fff6de','#8fcf4c'][Math.floor(rnd(5))]}));}
    if(name==='gold')burst(46,2.7,i=>({shape:i%4?GLOW:STAR,size:i%4?.09:.2,spin:3,color:i%2?'#ffc63c':'#fff0a8'}));
    if(name==='red')star(42,()=>({add:true,at:at.clone().add(V(-.05,rnd(-.12,.12),rnd(-.12,.12))),v:V(rnd(-.6,0),rnd(.4,2.6),rnd(-1.1,1.1)),g:-.6,drag:2,life:rnd(.5,1),size:rnd(.1,.22),shrink:true,color:rnd()>.5?'#ff5a2a':'#ffb03a'}));
    if(name==='blue'){burst(26,1.5,()=>({color:'#7fdcff'}));star(20,()=>({at:at.clone(),v:V(rnd(-1,-.2),rnd(1,2.6),rnd(-1,1)),g:5.5,life:.8,size:rnd(.05,.1),shape:GLOW,color:'#8fe2ff'}));}
    if(name==='dark'||name==='pale')star(name==='dark'?22:12,()=>({at:at.clone(),v:V(rnd(-.7,-.1),rnd(-.1,.7),rnd(-.6,.6)),drag:1.6,life:rnd(.7,1.2),size:rnd(.22,.42),alpha:.42,color:name==='dark'?'#6f5d92':'#dcc79c'}));
  }else star(24,()=>({at:at.clone(),v:V(rnd(-.8,.8),rnd(.3,1.9),rnd(-.9,.9)),g:3,life:rnd(.6,1.1),size:rnd(.08,.2),shape:LEAF,spin:rnd(-9,9),color:rnd()>.5?'#8fa838':'#c67a42'}));
}
function clearShow(){label.visible=raysMesh.visible=flash.visible=false;for(const r of rings)r.visible=false;}
// s: {phase:'draw'|'aim'|'fly'|'show', t:그 단계의 진행(0~1), ms, aim, hit, points, wind, hidden: 멈춘 동안 조준점 숨김}
function render(s,dt){
  dt=Math.min(.05,dt);const sec=s.ms/1000,changed=s.phase!==lastPhase;wave.value+=dt*(calm?.25:1);
  if(changed){
    if(s.phase==='aim'){clearShow();from=lastPhase==='show'&&!calm?{p:shot.pos.clone(),l:shot.look.clone(),f:shot.fov}:null;wasAim=null;}
    if(s.phase==='fly'){flyer=makeArrow(1);scene.add(flyer);arrows.push(flyer);impactDone=false;}
    lastPhase=s.phase;
  }
  if(s.phase==='draw'){pose((s.t*6.2-1.2)/2.5);if(calm)pose(1);introCam(s.t);}
  else if(s.phase==='aim'){
    const [p,l,f]=aimCam();if(!calm)p.add(V(0,Math.sin(wave.value*1.1)*.018,Math.sin(wave.value*.8)*.025));setCam(p,l,f);
    if(from){const k=ease(sec/.32);if(k>=1)from=null;else setCam(lerpV(from.p,p,k),lerpV(from.l,l,k),mix(from.f,f,k));}
  }else if(s.phase==='fly'){
    const end=s.points?faceAt(s.hit):missAt(s.hit),k=clamp(s.t),q=k<.5?k*1.35:mix(.675,1,(k-.5)/.5),pos=flight(q,s.aim,end),d=flight(Math.min(1.02,q+.02),s.aim,end).sub(pos);
    flyer.position.copy(pos);if(d.length()>.001)flyer.quaternion.setFromUnitVectors(V(1,0,0),d.normalize());flyer.rotateX(sec*22);
    if(calm){const [p,l,f]=aimCam();setCam(p,l,f);}
    else{const near=ease((k-.55)/.45);setCam(pos.clone().add(V(mix(-1.75,-1.9,near),mix(.3,.42,near),mix(.42,.95,near))),pos.clone().add(V(1.6,-.02,0)),mix(62,44,near));}
  }
  if(s.phase==='show'){
    const at=s.points?faceAt(s.hit):missAt(s.hit),T=TIER[tierOf(s.points)];
    if(!impactDone){impactDone=true;strike(s.points,s.points?at.clone():at.clone().add(V(0,.08,0)));}
    const wob=calm?0:s.points?Math.exp(-sec*5)*Math.sin(sec*52)*.13:Math.exp(-sec*4)*Math.sin(sec*40)*.1;
    if(s.points){flyer.position.copy(at).x+=.12;flyer.rotation.set(0,wob*.6,-.05+wob);if(!calm)board.rotation.z=Math.exp(-sec*6)*Math.sin(sec*30)*.018;}
    else{flyer.position.copy(at).y=-.06;flyer.rotation.set(0,0,-.5+wob);}
    const eye=s.points?at.clone():at.clone().add(V(0,.35,0)),k=calm?1:out(sec/1.6),w=wide(),side=s.hit.x>0?-1:1;
    setCam(eye.clone().add(V(mix(-2.5,-3.15,k)*w,mix(.22,.3,k),side*mix(1.15,.85,k)*w)),lerpV(eye,V(17.8,1.42,0),.34).add(V(0,.16,0)),40);
    // 카메라를 먼저 놓아야 글자가 카메라를 바라본다.
    cam.position.copy(shot.pos);cam.lookAt(shot.look);
    const base=s.points?at.clone():at.clone().add(V(0,.95,0)),i=sec,pop=calm?1:i<.09?0:i<.3?1+.35*Math.sin((i-.09)/.21*Math.PI)*(1-(i-.09)/.5):1+Math.exp(-(i-.3)*9)*Math.sin((i-.3)*30)*.05,toCam=cam.position.clone().sub(base).normalize();
    label.visible=pop>0;label.position.copy(base).addScaledVector(toCam,.5).add(V(0,.46+(s.points?.06*out(i):-.12*ease((i-.3)/1.2)),0));label.scale.setScalar(Math.max(.01,pop*T.text));label.quaternion.copy(cam.quaternion);if(!s.points)label.rotateZ(-.16*ease((i-.25)/.5));
    flash.visible=!calm&&s.points>0&&i<.22;flash.position.copy(base).addScaledVector(toCam,.2);flash.quaternion.copy(cam.quaternion);flash.scale.setScalar(.6+i*5*(T.rays+.5));flash.material.color.set(T.glow);flash.material.opacity=1-i/.22;
    raysMesh.visible=T.rays>0;raysMesh.position.copy(label.position).addScaledVector(toCam,-.1);raysMesh.quaternion.copy(cam.quaternion);raysMesh.rotateZ(calm?0:i*.5);raysMesh.scale.setScalar(out(i/.35)*(.6+.4*T.rays));raysMesh.material.color.set(T.glow);raysMesh.material.opacity=.34*T.rays*(1-ease((i-1.4)/.8))*ease(i/.12);
    rings.forEach((r,n)=>{const k=(i-n*.13)/.62;r.visible=!calm&&s.points>0&&n<T.rings&&k>0&&k<1;if(!r.visible)return;r.position.copy(base).x-=.03;r.scale.setScalar(.06+out(k)*(.8+T.rays*.8));r.material.color.set(T.glow);r.material.opacity=(1-k)*.8;});
  }
  // 조준점: 움직이는 동안 벌어지고 멈추면 조여든다. 바람은 플레이어가 직접 읽어야 하므로 과녁 가운데와 상관없이 움직인다.
  sight.visible=!s.hidden&&(s.phase==='aim'||s.phase==='draw'&&!calm&&s.t*6.2>5.35);
  if(sight.visible){
    const born=s.phase==='draw'?out((s.t*6.2-5.35)/.6):1,moved=wasAim?Math.hypot(s.aim.x-wasAim.x,s.aim.y-wasAim.y)/Math.max(dt,.001):0;wasAim={...s.aim};
    steady=mix(steady,clamp(1-moved/.5),1-Math.exp(-dt*9));const beat=calm?0:Math.sin(wave.value*6);
    sight.position.copy(faceAt(s.aim)).x-=.08;sight.userData.ring.scale.setScalar((1.2-steady*.26+beat*.02)*(1+(1-born)*3.5));sight.userData.ring.rotation.z=(1-born)*2.6+steady*.785;sight.userData.dot.scale.setScalar(1+steady*.35+beat*.1);
  }
  hero.visible=s.phase==='draw';
  const fly=s.phase==='fly'&&!calm;for(const m of streaks){m.visible=fly;if(fly){const u=m.userData,x=((u.p-sec*3.2)%1+1)%1;m.material.opacity=.5*Math.min(1,sec*5);m.position.copy(flyer.position).add(V(mix(-1.2,4.5,x),Math.sin(u.a)*u.r,Math.cos(u.a)*u.r));m.rotation.x=u.a;m.scale.x=1.3;}}
  if(s.phase==='draw'&&!calm&&s.t*6.2>2.6&&s.t*6.2<4.3&&rnd()<dt*34){const a=rnd(TAU),o=V(1.18,.84,.12);emit({add:true,at:o.clone().add(V(Math.cos(a)*.5,Math.sin(a)*.5,rnd(-.2,.2))),v:V(-Math.cos(a),-Math.sin(a),0).multiplyScalar(1.05),life:.45,size:.05,color:'#ffe9a0',shrink:true});}
  shake*=Math.exp(-dt*7);
  cam.position.copy(shot.pos);if(shake>.0005)cam.position.add(V(rnd(-1,1),rnd(-1,1),rnd(-1,1)).multiplyScalar(shake));cam.lookAt(shot.look);cam.fov=shot.fov;cam.updateProjectionMatrix();cam.updateMatrixWorld();
  air(dt,s.phase==='draw'?null:s.wind,s.phase==='aim');runPool(glow,dt);runPool(bits,dt);
  const gust=s.wind&&s.phase!=='draw'?s.wind.speed:2;
  flags.forEach((f,i)=>f.rotation.x=.12+gust*.03+(.08+gust*.03)*Math.sin(wave.value*(2+gust*.35)+i*.8));
  for(const b of beams)b.material.opacity=now.beam*(.75+.25*Math.sin(wave.value*.6+b.userData.i*1.9))*(s.phase==='fly'?.4:1);
  dome.position.copy(cam.position);
  // 그림자는 여관 주인과 화살이 움직일 때만 다시 그린다.
  const cx=s.phase==='draw'&&s.t*6.2<4.6?3:16;sun.target.position.set(cx,0,0);sun.position.set(cx+now.at[0],now.at[1],now.at[2]);
  if(changed||s.phase==='draw'&&s.t*6.2<5||s.phase==='fly'||s.phase==='show'&&sec<.9)renderer.shadowMap.needsUpdate=true;
  composer.render(dt);
}
// 과녁 좌표를 장면 안의 화면 자리(CSS px)로 바꾼다.
function project(p){const v=faceAt(p).project(cam);return [(v.x+1)/2*width,(1-v.y)/2*height];}
function clear(){for(const a of arrows)scene.remove(a);arrows.length=0;flyer=null;clearShow();glow.list.length=bits.list.length=0;lastPhase='';from=null;shake=0;}
// 느린 기기에서는 해상도를 낮춘다. 더 낮출 수 없으면 false.
function lighten(){if(quality<.5)return false;quality*=.72;resize();return true;}
function destroy(){clear();sheet?.dispose();composer.dispose();renderer.dispose();renderer.forceContextLoss();}
return {dress,render,resize,project,clear,lighten,destroy,setTime,times:Object.keys(TIMES)};
};
